// The IMPALA encoder's layers, with fp32 arithmetic, as kernels that each do several of PyTorch's steps in one pass over the images (fused.py).
// One program a kernel: KERNEL_<kind> chooses it and NAME names it. Set by fused.py: CI CO (channels in and out), H W (the
// convolution's image), TH TW (a block's tile), SAT (where pool's second tile starts, in float4), and what each kernel says.
// Feature maps are [image, row, column, channel]; frames [image, channel, row, column] of bytes. How each map argument is kept in
// memory: XS (the input), MS (mask), KS (skip), OS (out), GS (a gradient that is read); 0 fp32, 1 bf16, 2 fp16 (`Map`).
//
// grid = (tiles of an image, images). A block loads its tile with a border of one pixel to shared memory. Every sum is added
// up in an order that doesn't depend on the tile, except in the two weight gradients, whose tiles are therefore the same on every card.

#define LOW __int_as_float(0xff800000)  // -infinity
#if CI % 4 == 0
typedef float4 vec;  // the input's channels go four at a time
#define V 4
#define PART(P, I) ((I) == 0 ? (P).x : (I) == 1 ? (P).y : (I) == 2 ? (P).z : (P).w)
#define ADD_PRODUCTS(A, P, Q) { A = fmaf(P.x, Q.x, A); A = fmaf(P.y, Q.y, A); A = fmaf(P.z, Q.z, A); A = fmaf(P.w, Q.w, A); }
#else
typedef float vec;
#define V 1
#define PART(P, I) (P)
#define ADD_PRODUCTS(A, P, Q) { A = fmaf(P, Q, A); }
#endif
#define G (CI / V)
#define PART4(P, I) ((I) == 0 ? (P).x : (I) == 1 ? (P).y : (I) == 2 ? (P).z : (P).w)
#define INSIDE(Y, X, ROWS, COLS) ((unsigned)(Y) < (unsigned)(ROWS) && (unsigned)(X) < (unsigned)(COLS))
#define EACH(I, N) for (int I = threadIdx.x; I < (N); I += blockDim.x)
// A where M > 0 or M is NaN, else 0: ReLU, and its gradient, keep a NaN as PyTorch's do.
#define OPEN(M) (!((M) <= 0.0f))
#define WHERE(M, A) make_float4(OPEN(M.x) ? A.x : 0.0f, OPEN(M.y) ? A.y : 0.0f, OPEN(M.z) ? A.z : 0.0f, OPEN(M.w) ? A.w : 0.0f)
#define TILES(N, T) (((N) + (T) - 1) / (T))
#define PH TILES(H, 2)  // the pooled image
#define PW TILES(W, 2)

#ifndef XS
#define XS 0
#endif
#ifndef MS
#define MS 0
#endif
#ifndef KS
#define KS 0
#endif
#ifndef OS
#define OS 0
#endif
#ifndef GS
#define GS 0
#endif

// Four channels of a feature map as kept in memory, F: 0 fp32, 1 bf16, 2 fp16. Read as fp32; written rounded to the nearest
// (cvt.rn), so a NaN stays a NaN and what is beyond the range becomes an infinity, as PyTorch's conversions do.
template <int F> struct Map {
  typedef float4 T;
  static __device__ __forceinline__ float4 get(T v) { return v; }
  static __device__ __forceinline__ T put(float4 v) { return v; }
  static __device__ __forceinline__ float one(const void* p, size_t i) { return ((const float*)p)[i]; }
};
template <> struct Map<1> {
  typedef uint2 T;
  static __device__ __forceinline__ float half(unsigned short b) { return __uint_as_float((unsigned)b << 16); }
  static __device__ __forceinline__ float4 get(T v) { return make_float4(half(v.x & 0xffff), half(v.x >> 16), half(v.y & 0xffff), half(v.y >> 16)); }
  static __device__ __forceinline__ unsigned pack(float a, float b) { unsigned r; asm("cvt.rn.bf16x2.f32 %0, %1, %2;" : "=r"(r) : "f"(b), "f"(a)); return r; }
  static __device__ __forceinline__ T put(float4 v) { return make_uint2(pack(v.x, v.y), pack(v.z, v.w)); }
  static __device__ __forceinline__ float one(const void* p, size_t i) { return half(((const unsigned short*)p)[i]); }
};
template <> struct Map<2> {
  typedef uint2 T;
  static __device__ __forceinline__ float half(unsigned short b) { float f; asm("cvt.f32.f16 %0, %1;" : "=f"(f) : "h"(b)); return f; }
  static __device__ __forceinline__ float4 get(T v) { return make_float4(half(v.x & 0xffff), half(v.x >> 16), half(v.y & 0xffff), half(v.y >> 16)); }
  static __device__ __forceinline__ unsigned pack(float a, float b) { unsigned r; asm("cvt.rn.f16x2.f32 %0, %1, %2;" : "=r"(r) : "f"(b), "f"(a)); return r; }
  static __device__ __forceinline__ T put(float4 v) { return make_uint2(pack(v.x, v.y), pack(v.z, v.w)); }
  static __device__ __forceinline__ float one(const void* p, size_t i) { return half(((const unsigned short*)p)[i]); }
};
typedef Map<XS>::T xmap;
typedef Map<MS>::T mmap;
typedef Map<KS>::T kmap;
typedef Map<OS>::T omap;
typedef Map<GS>::T gmap;

extern __shared__ float4 pool[];

// rows x cols of the input from (y0, x0), 0 outside the image.
#if FRAMES
typedef unsigned char pixel;
static __device__ __forceinline__ void load(vec* to, const pixel* x, int n, int rows, int cols, int y0, int x0) {
  EACH(i, rows * cols * CI) {
    const int c = i / (rows * cols), p = i - c * rows * cols, y = y0 + p / cols, z = x0 + p % cols;
    ((float*)to)[p * CI + c] = INSIDE(y, z, H, W) ? (float)x[(((size_t)n * CI + c) * H + y) * W + z] * (1.0f / 255.0f) : 0.0f;
  }
}
#else
typedef xmap pixel;
static __device__ __forceinline__ void load(vec* to, const pixel* x, int n, int rows, int cols, int y0, int x0) {
  EACH(i, rows * cols * G) {
    const int p = i / G, y = y0 + p / cols, z = x0 + p % cols;
    float4 v = make_float4(0.0f, 0.0f, 0.0f, 0.0f);
    if (INSIDE(y, z, H, W)) v = Map<XS>::get(x[(((size_t)n * H + y) * W + z) * G + i % G]);
#if RELU
    v = WHERE(v, v);
#endif
    to[i] = v;
  }
}
#endif

#if CONVOLVES
// [g][row][column][out channel][in channel of g]. In constant memory one read serves a warp's 32 threads; from shared memory
// every thread would read each weight for itself, and that, not the arithmetic, would set the speed.
__constant__ vec weights[9 * CO * G];

// The 3x3 convolution at a tile's pixel; x has `cols + 2` columns.
static __device__ __forceinline__ void convolve(float a[CO], const vec* x, int at, int cols) {
  const vec* from = x + (at / cols * (cols + 2) + at % cols) * G;
#pragma unroll
  for (int o = 0; o < CO; o++) a[o] = 0.0f;
  for (int g = 0; g < G; g++)
    for (int r = 0; r < 3; r++)
      for (int c = 0; c < 3; c++) {
        const vec v = from[(r * (cols + 2) + c) * G + g];
#pragma unroll
        for (int o = 0; o < CO; o++) {
          const vec w = weights[((g * 3 + r) * 3 + c) * CO + o];
          ADD_PRODUCTS(a[o], v, w)
        }
      }
}
#endif

#ifdef KERNEL_CONV
// out = (conv(x) + bias) where mask > 0, + skip; bias, mask and skip may be null. With RELU x goes through one first.
extern "C" __global__ void NAME(const pixel* __restrict__ x, const float4* __restrict__ bias, const mmap* __restrict__ mask, const kmap* __restrict__ skip, omap* __restrict__ out) {
  const int n = blockIdx.y, r0 = blockIdx.x / TILES(W, TW) * TH, c0 = blockIdx.x % TILES(W, TW) * TW;
  load((vec*)pool, x, n, TH + 2, TW + 2, r0 - 1, c0 - 1);
  __syncthreads();
  const int t = threadIdx.x, r = r0 + t / TW, c = c0 + t % TW;
  if (r >= H || c >= W) return;
  float a[CO];
  convolve(a, (const vec*)pool, t, TW);
#pragma unroll
  for (int o = 0; o < CO / 4; o++) {
    const size_t to = (((size_t)n * H + r) * W + c) * (CO / 4) + o;
    float4 v = make_float4(a[4 * o], a[4 * o + 1], a[4 * o + 2], a[4 * o + 3]);
    if (bias) v = make_float4(v.x + bias[o].x, v.y + bias[o].y, v.z + bias[o].z, v.w + bias[o].w);
    if (mask) { const float4 m = Map<MS>::get(mask[to]); v = WHERE(m, v); }
    if (skip) { const float4 s = Map<KS>::get(skip[to]); v = make_float4(v.x + s.x, v.y + s.y, v.z + s.z, v.w + s.w); }
    out[to] = Map<OS>::put(v);
  }
}
#endif

#ifdef KERNEL_CONV_WEIGHTS
// g [N, H, W, CO], the gradient of the convolution's output -> part [N * S, CO * CI * 9 + CO], what each image and share adds to
// the gradient of the weights [co][ci][row][column] and, last, of the bias. One block an image; a thread takes 4 x 4 channels,
// one of the kernel's rows and every S-th row of a tile.
#define GO (CO / 4)
extern "C" __global__ void NAME(const pixel* __restrict__ x, const gmap* __restrict__ g, float* __restrict__ part) {
  float4 *sx = pool, *sg = pool + SAT;
  const int n = blockIdx.y, t = threadIdx.x, gi = t % G, go = t / G % GO, row = t / (G * GO) % 3, s = t / (G * GO * 3);
  float a[3][4][4];
  float4 bias = make_float4(0.0f, 0.0f, 0.0f, 0.0f);
#pragma unroll
  for (int i = 0; i < 48; i++) a[i / 16][i / 4 % 4][i % 4] = 0.0f;
  for (int r0 = 0; r0 < H; r0 += TH)
    for (int c0 = 0; c0 < W; c0 += TW) {
      __syncthreads();
      load(sx, x, n, TH + 2, TW + 2, r0 - 1, c0 - 1);
      EACH(i, TH * TW * GO) {
        const int p = i / GO, y = r0 + p / TW, z = c0 + p % TW;
        sg[i] = y < H && z < W ? Map<GS>::get(g[(((size_t)n * H + y) * W + z) * GO + i % GO]) : make_float4(0.0f, 0.0f, 0.0f, 0.0f);
      }
      __syncthreads();
      for (int r = s; r < TH; r += S) {
        const float4* from = sx + (r + row) * (TW + 2) * G + gi;
        float4 v[3];
        v[1] = from[0]; v[2] = from[G];
        for (int c = 0; c < TW; c++) {
          const float4 d = sg[(r * TW + c) * GO + go];
          bias = make_float4(bias.x + d.x, bias.y + d.y, bias.z + d.z, bias.w + d.w);
          v[0] = v[1]; v[1] = v[2]; v[2] = from[(c + 2) * G];
#pragma unroll
          for (int k = 0; k < 3; k++)
#pragma unroll
            for (int o = 0; o < 4; o++)
#pragma unroll
              for (int i = 0; i < 4; i++) a[k][o][i] = fmaf(PART4(d, o), PART4(v[k], i), a[k][o][i]);
        }
      }
    }
  float* to = part + ((size_t)n * S + s) * (CO * CI * 9 + CO);
#pragma unroll
  for (int k = 0; k < 3; k++)
#pragma unroll
    for (int o = 0; o < 4; o++)
#pragma unroll
      for (int i = 0; i < 4; i++) to[((go * 4 + o) * CI + gi * 4 + i) * 9 + row * 3 + k] = a[k][o][i];
  if (gi == 0 && row == 0) ((float4*)(to + CO * CI * 9))[go] = bias;
}
#endif

#ifdef KERNEL_ENTRY
// Convolution, bias and 3x3 max-pool with stride 2: out [N, PH, PW, CO], and won: which of its window's 9 pixels it took.
#define ROWS (2 * TH + 1)
#define COLS (2 * TW + 1)
extern "C" __global__ void NAME(const pixel* __restrict__ x, const float4* __restrict__ bias, omap* __restrict__ out, uchar4* __restrict__ won) {
  float4* sc = pool + SAT;
  const int n = blockIdx.y, r0 = blockIdx.x / TILES(PW, TW) * TH, c0 = blockIdx.x % TILES(PW, TW) * TW, y0 = 2 * r0 - 1, x0 = 2 * c0 - 1;
  load((vec*)pool, x, n, ROWS + 2, COLS + 2, y0 - 1, x0 - 1);
  __syncthreads();
  const int t = threadIdx.x;
  if (t < ROWS * COLS) {
    float a[CO];
    convolve(a, (const vec*)pool, t, COLS);
#pragma unroll
    for (int o = 0; o < CO / 4; o++) sc[t * (CO / 4) + o] = make_float4(a[4 * o] + bias[o].x, a[4 * o + 1] + bias[o].y, a[4 * o + 2] + bias[o].z, a[4 * o + 3] + bias[o].w);
  }
  __syncthreads();
  EACH(i, TH * TW * CO / 4) {
    const int q = i / (CO / 4), o = i % (CO / 4), r = q / TW, c = q % TW;
    if (r0 + r >= PH || c0 + c >= PW) continue;
    float most[4] = {LOW, LOW, LOW, LOW};
    int at[4] = {-1, -1, -1, -1};
#pragma unroll
    for (int k = 0; k < 9; k++) {
      const int y = 2 * r + k / 3, z = 2 * c + k % 3;
      if (!INSIDE(y0 + y, x0 + z, H, W)) continue;
      const float4 v = sc[(y * COLS + z) * (CO / 4) + o];
#pragma unroll
      for (int j = 0; j < 4; j++) {
        const float e = PART4(v, j);
        // As in PyTorch: the first of equals wins (the first pixel inside, if all are -infinity), and the last NaN.
        if (e > most[j] || e != e || at[j] < 0) { most[j] = e; at[j] = k; }
      }
    }
    const size_t to = (((size_t)n * PH + r0 + r) * PW + c0 + c) * (CO / 4) + o;
    out[to] = Map<OS>::put(make_float4(most[0], most[1], most[2], most[3]));
    won[to] = make_uchar4(at[0], at[1], at[2], at[3]);
  }
}
#endif

#ifdef KERNEL_ENTRY_WEIGHTS
// g [N, PH, PW, CO], the gradient of the entry's output -> part, as KERNEL_CONV_WEIGHTS. Only a pixel that won has a gradient, so
// only those are visited: at most one in four. A thread takes an output channel, GT of the input's groups and every S-th pooled pixel.
extern "C" __global__ void NAME(const pixel* __restrict__ x, const void* __restrict__ g, const unsigned char* __restrict__ won, float* __restrict__ part) {
  vec* sx = (vec*)pool;
  const int n = blockIdx.y, t = threadIdx.x, co = t % CO, s = t / CO % S, gi = t / (CO * S) * GT;
  float a[GT * V][9], bias = 0.0f;
#pragma unroll
  for (int i = 0; i < GT * V * 9; i++) a[i / 9][i % 9] = 0.0f;
  for (int r0 = 0; r0 < PH; r0 += TH)
    for (int c0 = 0; c0 < PW; c0 += TW) {
      __syncthreads();
      load(sx, x, n, 2 * TH + 3, 2 * TW + 3, 2 * r0 - 2, 2 * c0 - 2);
      __syncthreads();
      for (int q = s; q < TH * TW; q += S) {
        const int r = q / TW, c = q % TW;
        if (r0 + r >= PH || c0 + c >= PW) continue;
        const size_t i = (((size_t)n * PH + r0 + r) * PW + c0 + c) * CO + co;
        const float d = Map<GS>::one(g, i);
        const int at = won[i];
        const vec* from = sx + ((2 * r + at / 3) * (2 * TW + 3) + 2 * c + at % 3) * G + gi;
        bias += d;
#pragma unroll
        for (int k = 0; k < 9; k++)
#pragma unroll
          for (int j = 0; j < GT; j++) {
            const vec v = from[(k / 3 * (2 * TW + 3) + k % 3) * G + j];
#pragma unroll
            for (int e = 0; e < V; e++) a[j * V + e][k] = fmaf(d, PART(v, e), a[j * V + e][k]);
          }
      }
    }
  float* to = part + ((size_t)n * S + s) * (CO * CI * 9 + CO);
#pragma unroll
  for (int i = 0; i < GT * V * 9; i++) to[(co * CI + gi * V) * 9 + i] = a[i / 9][i % 9];
  if (gi == 0) to[CO * CI * 9 + co] = bias;
}
#endif

#ifdef KERNEL_ENTRY_INPUT
// The gradient of the entry's input, [N, H, W, CO]. It runs the transposed convolution, so here CI is the entry's output channels.
extern "C" __global__ void NAME(const gmap* __restrict__ g, const uchar4* __restrict__ won, omap* __restrict__ out) {
  const int n = blockIdx.y, r0 = blockIdx.x / TILES(W, TW) * TH, c0 = blockIdx.x % TILES(W, TW) * TW;
  EACH(i, (TH + 2) * (TW + 2) * G) {  // what the pooling sends back to a pixel: the gradients of the windows it won
    const int p = i / G, j = i % G, y = r0 - 1 + p / (TW + 2), z = c0 - 1 + p % (TW + 2);
    float4 v = make_float4(0.0f, 0.0f, 0.0f, 0.0f);
    if (INSIDE(y, z, H, W))
      for (int r = y / 2; r <= (y + 1) / 2; r++)
        for (int c = z / 2; c <= (z + 1) / 2; c++) {
          if (r >= PH || c >= PW) continue;
          const size_t q = (((size_t)n * PH + r) * PW + c) * G + j;
          const int k = (y - 2 * r + 1) * 3 + z - 2 * c + 1;
          const uchar4 at = won[q];
          const float4 d = Map<GS>::get(g[q]);
          if (at.x == k) v.x += d.x;
          if (at.y == k) v.y += d.y;
          if (at.z == k) v.z += d.z;
          if (at.w == k) v.w += d.w;
        }
    pool[i] = v;
  }
  __syncthreads();
  const int t = threadIdx.x, r = r0 + t / TW, c = c0 + t % TW;
  if (t >= TH * TW || r >= H || c >= W) return;
  float a[CO];
  convolve(a, pool, t, TW);
#pragma unroll
  for (int o = 0; o < CO / 4; o++) out[(((size_t)n * H + r) * W + c) * (CO / 4) + o] = Map<OS>::put(make_float4(a[4 * o], a[4 * o + 1], a[4 * o + 2], a[4 * o + 3]));
}
#endif
