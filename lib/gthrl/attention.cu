// An attention block's layers over cells [sample, cell, channel] in fp32, as kernels that each do several of PyTorch's steps in
// one pass over the cells (attention.py). One program a kernel: KERNEL_<kind> chooses it and NAME names it. Set by attention.py:
// CELLS (cells a sample), TT (cells a block of the dense kernels), EPS (the norms'), and what each kernel says.
//
// grid = (blocks a sample, samples). Every sum is added up in an order that the blocks' and threads' sizes don't change, except
// the norms' gain and shift gradients, which are summed by blocks of TT cells: TT is therefore the same on every card.

#define LOW __int_as_float(0xff800000)  // -infinity
#define EACH(I, N) for (int I = threadIdx.x; I < (N); I += blockDim.x)
#define MIN(A, B) ((A) < (B) ? (A) : (B))
// True where M > 0 or M is NaN: ReLU, and its gradient, keep a NaN as PyTorch's do.
#define OPEN(M) (!((M) <= 0.0f))
#define PART4(P, I) ((I) == 0 ? (P).x : (I) == 1 ? (P).y : (I) == 2 ? (P).z : (P).w)
#define ADD_PRODUCTS(A, P, Q) { A = fmaf(P.x, Q.x, A); A = fmaf(P.y, Q.y, A); A = fmaf(P.z, Q.z, A); A = fmaf(P.w, Q.w, A); }
#ifndef AT4  // four floats at a pointer that attention.py keeps at a multiple of 16 bytes
#define AT4(P) ((const float4*)(P))
#endif

extern __shared__ float4 pool[];

static __device__ __forceinline__ float4 zero4() { return make_float4(0.0f, 0.0f, 0.0f, 0.0f); }
static __device__ __forceinline__ float4 scaled(float4 v, float s) { return make_float4(v.x * s, v.y * s, v.z * s, v.w * s); }
// a + s * v
static __device__ __forceinline__ float4 added(float4 a, float s, float4 v) { return make_float4(fmaf(s, v.x, a.x), fmaf(s, v.y, a.y), fmaf(s, v.z, a.z), fmaf(s, v.w, a.w)); }

#if defined(KERNEL_DENSE) || defined(KERNEL_DENSE_WEIGHTS) || defined(KERNEL_DENSE_BACK)
// F: what a layer does to its input before the product. 0 nothing, 1 GELU, 2 ReLU, 3 layer norm, 4 RMS norm.
// XC: the input's channels. Both norms take one thread a cell, so a cell's sums are in its channels' order.
#ifdef KERNEL_DENSE_BACK
#define XC CO
#else
#define XC CI
#endif
#define NORM (F == 3 || F == 4)

static __device__ __forceinline__ float gelu(float v) { return 0.5f * v * (1.0f + erff(v * 0.70710678118654752f)); }
// GELU's slope: Phi(v) + v * phi(v).
static __device__ __forceinline__ float gelu_slope(float v) { return fmaf(v * 0.39894228040143268f, expf(-0.5f * v * v), 0.5f * (1.0f + erff(v * 0.70710678118654752f))); }

#if NORM
struct Stats { float mean, r; };  // normalized = (x - mean) * r
static __device__ __forceinline__ Stats stats(const float* x) {
  float mean = 0.0f, square = 0.0f;
#if F == 3
  for (int i = 0; i < XC; i++) mean += x[i];
  mean /= XC;
#endif
  for (int i = 0; i < XC; i++) { const float c = x[i] - mean; square = fmaf(c, c, square); }
  Stats s;
  s.mean = mean;
  s.r = 1.0f / sqrtf(square / XC + EPS);
  return s;
}
#endif

// The input of the layer for `tile` cells from x, the first `cells` of them inside the sample: zeros for the others.
static __device__ __forceinline__ void load(float* to, const float* x, int tile, int cells, const float* gain, const float* shift) {
#if NORM
  EACH(t, tile) {
    const float* from = x + (size_t)t * XC;
    if (t >= cells) {
      for (int i = 0; i < XC; i++) to[t * XC + i] = 0.0f;
      continue;
    }
    const Stats s = stats(from);
    for (int i = 0; i < XC; i++) {
      float v = (from[i] - s.mean) * s.r * gain[i];
      if (shift) v += shift[i];
      to[t * XC + i] = v;
    }
  }
#else
  EACH(i, tile * XC) {
    float v = i / XC < cells ? x[i] : 0.0f;
#if F == 1
    v = gelu(v);
#elif F == 2
    v = OPEN(v) ? v : 0.0f;
#endif
    to[i] = v;
  }
#endif
}
#endif

#ifdef KERNEL_DENSE
// out[cell][o0 + o] = bias + sum over i of weights[o][i] * f(x)[cell][i], plus skip[cell][o0 + o] where skip isn't null, for CO of
// the layer's CT outputs. A thread takes a cell and OT outputs; a warp's threads share the outputs, so a weight is one read for
// 32 threads (constant memory, as in fused.cu). TT is a multiple of 32.
__constant__ float4 weights[CI / 4 * CO];  // [four inputs][output]
extern "C" __global__ void NAME(const float* __restrict__ x, const float* __restrict__ gain, const float* __restrict__ shift, const float* __restrict__ bias, const float* __restrict__ skip, float* __restrict__ out, int o0) {
  const int n = blockIdx.y, t0 = blockIdx.x * TT, cells = MIN(TT, CELLS - t0);
  const size_t first = (size_t)n * CELLS + t0;
  load((float*)pool, x + first * CI, TT, cells, gain, shift);
  __syncthreads();
  const int t = threadIdx.x % TT, og = threadIdx.x / TT;
  if (t >= cells) return;
  float a[OT];
#pragma unroll
  for (int o = 0; o < OT; o++) a[o] = 0.0f;
  const float4* from = pool + t * (CI / 4);
  for (int g = 0; g < CI / 4; g++) {
    const float4 v = from[g];
#pragma unroll
    for (int o = 0; o < OT; o++) {
      const float4 w = weights[g * CO + og * OT + o];
      ADD_PRODUCTS(a[o], v, w)
    }
  }
  const size_t to = (first + t) * CT + o0 + og * OT;
#pragma unroll
  for (int o = 0; o < OT; o++) {
    float v = a[o];
    if (bias) v += bias[o0 + og * OT + o];
    if (skip) v += skip[to + o];
    out[to + o] = v;
  }
}
#endif

#ifdef KERNEL_DENSE_WEIGHTS
// dy [sample, cell, CT], the gradient of the layer's output -> part [sample, CT * CI + CT]: what each sample adds to the gradient of
// the weights [output][input] and, last, of the bias, for the CO outputs from o0. One block a sample; a thread takes 4 x 4
// weights and adds up over the sample's cells in their order, TT of them in shared memory at a time.
#define GI (CI / 4)
#define GO (CO / 4)
extern "C" __global__ void NAME(const float* __restrict__ x, const float* __restrict__ gain, const float* __restrict__ shift, const float* __restrict__ dy, float* __restrict__ part, int o0) {
  float4* sg = pool + TT * GI;
  const int n = blockIdx.y, gi = threadIdx.x % GI, go = threadIdx.x / GI;
  float a[4][4];
  float4 bias = zero4();
#pragma unroll
  for (int i = 0; i < 16; i++) a[i / 4][i % 4] = 0.0f;
  for (int t0 = 0; t0 < CELLS; t0 += TT) {
    const int cells = MIN(TT, CELLS - t0);
    const size_t first = (size_t)n * CELLS + t0;
    __syncthreads();
    load((float*)pool, x + first * CI, TT, cells, gain, shift);
    EACH(i, TT * GO) {
      const int t = i / GO;
      sg[i] = t < cells ? *AT4(dy + (first + t) * CT + o0 + 4 * (i % GO)) : zero4();
    }
    __syncthreads();
    for (int t = 0; t < cells; t++) {
      const float4 d = sg[t * GO + go], v = pool[t * GI + gi];
      bias = make_float4(bias.x + d.x, bias.y + d.y, bias.z + d.z, bias.w + d.w);
#pragma unroll
      for (int o = 0; o < 4; o++)
#pragma unroll
        for (int i = 0; i < 4; i++) a[o][i] = fmaf(PART4(d, o), PART4(v, i), a[o][i]);
    }
  }
  float* to = part + (size_t)n * (CT * CI + CT);
#pragma unroll
  for (int o = 0; o < 4; o++)
#pragma unroll
    for (int i = 0; i < 4; i++) to[(o0 + go * 4 + o) * CI + gi * 4 + i] = a[o][i];
  if (gi == 0) {
    float* b = to + CT * CI + o0 + go * 4;
    b[0] = bias.x; b[1] = bias.y; b[2] = bias.z; b[3] = bias.w;
  }
}
#endif

#ifdef KERNEL_DENSE_BACK
// The gradient of a layer's input, [sample, cell, CO], from its output's dy [sample, cell, CI]: here CI is the layer's outputs
// and CO its inputs. The transposed product first (with MATVEC; without it dy is that product already, [sample, cell, CO]), then
// back through what the layer did to its input x (F), plus skip where it isn't null. For a norm also part [sample * BLOCKS,
// CO (gain) + CO (shift, layer norm only)]: what each block of TT cells adds to the gradients of the gain and the shift.
#if MATVEC
__constant__ float4 weights[CI / 4 * CO];  // [four outputs of the layer][input]
#endif
extern "C" __global__ void NAME(const float* __restrict__ dy, const float* __restrict__ x, const float* __restrict__ gain, const float* __restrict__ skip, float* __restrict__ out, float* __restrict__ part) {
  float *sd = (float*)pool, *se = sd + TT * CO;  // the product; for a norm, times the normalized input
  const int n = blockIdx.y, t0 = blockIdx.x * TT, cells = MIN(TT, CELLS - t0);
  const size_t first = (size_t)n * CELLS + t0;
#if MATVEC
  float4* sdy = pool + 2 * TT * (CO / 4);
  EACH(i, TT * (CI / 4)) sdy[i] = i / (CI / 4) < cells ? *AT4(dy + first * CI + 4 * i) : zero4();
  __syncthreads();
  if (threadIdx.x < TT * (CO / OT)) {
    const int t = threadIdx.x % TT, og = threadIdx.x / TT;
    float a[OT];
#pragma unroll
    for (int o = 0; o < OT; o++) a[o] = 0.0f;
    for (int g = 0; g < CI / 4; g++) {
      const float4 v = sdy[t * (CI / 4) + g];
#pragma unroll
      for (int o = 0; o < OT; o++) {
        const float4 w = weights[g * CO + og * OT + o];
        ADD_PRODUCTS(a[o], v, w)
      }
    }
#pragma unroll
    for (int o = 0; o < OT; o++) sd[t * CO + og * OT + o] = a[o];
  }
#else
  EACH(i, TT * CO) sd[i] = i / CO < cells ? dy[first * CO + i] : 0.0f;
#endif
  __syncthreads();
#if NORM
  // With h = (x - mean) * r and d = product * gain: the input's gradient is r * (d - mean(d) - h * mean(d * h)); RMS has no mean(d).
  EACH(t, TT) {
    if (t >= cells) {
      for (int i = 0; i < CO; i++) se[t * CO + i] = 0.0f;
      continue;
    }
    const float* from = x + (first + t) * CO;
    const Stats s = stats(from);
    float m1 = 0.0f, m2 = 0.0f;
    for (int i = 0; i < CO; i++) {
      const float h = (from[i] - s.mean) * s.r, d = sd[t * CO + i] * gain[i];
#if F == 3
      m1 += d;
#endif
      m2 = fmaf(d, h, m2);
    }
    m1 /= CO;
    m2 /= CO;
    for (int i = 0; i < CO; i++) {
      const float h = (from[i] - s.mean) * s.r, d = sd[t * CO + i] * gain[i];
      float v = s.r * (d - m1 - h * m2);
      if (skip) v += skip[(first + t) * CO + i];
      out[(first + t) * CO + i] = v;
      se[t * CO + i] = sd[t * CO + i] * h;
    }
  }
  __syncthreads();
  EACH(i, CO) {
    float g = 0.0f, b = 0.0f;
    for (int t = 0; t < cells; t++) { g += se[t * CO + i]; b += sd[t * CO + i]; }
    float* to = part + ((size_t)n * BLOCKS + blockIdx.x) * (F == 3 ? 2 * CO : CO);
    to[i] = g;
#if F == 3
    to[CO + i] = b;
#endif
  }
#else
  EACH(i, cells * CO) {
    float v = sd[i];
#if F == 1
    v *= gelu_slope(x[first * CO + i]);
#elif F == 2
    v = OPEN(x[first * CO + i]) ? v : 0.0f;
#endif
    if (skip) v += skip[first * CO + i];
    out[first * CO + i] = v;
  }
#endif
}
#endif

#if defined(KERNEL_ATTEND) || defined(KERNEL_ATTEND_BACK)
// qkv [sample, cell, 3 * WIDTH]: queries, keys and values, each [head][D]. grid = (heads, samples): a block takes one head of one
// sample, with its keys and values in shared memory. The CELLS x CELLS weights are never stored: a thread takes a query, finds the
// largest score, then adds up over the keys in their order. SCALE is 1 / sqrt(D).
#define DG (D / 4)
#define WIDTH (HEADS * D)
static __device__ __forceinline__ float dot(const float4* a, const float4* b) {
  float s = 0.0f;
#pragma unroll
  for (int g = 0; g < DG; g++) ADD_PRODUCTS(s, a[g], b[g])
  return s;
}
#endif

#ifdef KERNEL_ATTEND
// out [sample, cell, WIDTH]: softmax over the keys of SCALE * q . k, times the values.
extern "C" __global__ void NAME(const float* __restrict__ qkv, float* __restrict__ out) {
  float4 *sk = pool, *sv = pool + CELLS * DG;
  const int n = blockIdx.y, h = blockIdx.x;
  const float* from = qkv + (size_t)n * CELLS * 3 * WIDTH + h * D;
  EACH(i, CELLS * DG) {
    const float* at = from + (size_t)(i / DG) * 3 * WIDTH + 4 * (i % DG);
    sk[i] = *AT4(at + WIDTH);
    sv[i] = *AT4(at + 2 * WIDTH);
  }
  __syncthreads();
  EACH(i, CELLS) {
    float4 q[DG], a[DG];
#pragma unroll
    for (int g = 0; g < DG; g++) { q[g] = scaled(*AT4(from + (size_t)i * 3 * WIDTH + 4 * g), SCALE); a[g] = zero4(); }
    float most = LOW, z = 0.0f;
    for (int j = 0; j < CELLS; j++) {
      const float s = dot(q, sk + j * DG);
      if (s > most) most = s;
    }
    for (int j = 0; j < CELLS; j++) {
      const float e = expf(dot(q, sk + j * DG) - most);  // a NaN score, or scores that are all -infinity, give NaN, as PyTorch's softmax
      z += e;
#pragma unroll
      for (int g = 0; g < DG; g++) a[g] = added(a[g], e, sv[j * DG + g]);
    }
    float* to = out + ((size_t)n * CELLS + i) * WIDTH + h * D;
#pragma unroll
    for (int g = 0; g < DG; g++) { to[4 * g] = a[g].x / z; to[4 * g + 1] = a[g].y / z; to[4 * g + 2] = a[g].z / z; to[4 * g + 3] = a[g].w / z; }
  }
}
#endif

#ifdef KERNEL_ATTEND_BACK
// do_ [sample, cell, WIDTH], the gradient of attend's output o -> dqkv, the gradient of qkv. With p the weights, t[i][j] = do[i] . v[j]
// and c[i] = do[i] . o[i], the scores' gradient is ds[i][j] = p[i][j] * (t[i][j] - c[i]), and
//   dq[i] = SCALE * sum over j of ds[i][j] * k[j],  dk[j] = SCALE * sum over i of ds[i][j] * q[i],  dv[j] = sum over i of p[i][j] * do[i].
// A thread first takes a query (dq, and the row's largest score, 1 / its sum and c into shared memory), then a key (dk, dv, with
// the weights computed again from those).
extern "C" __global__ void NAME(const float* __restrict__ qkv, const float* __restrict__ o, const float* __restrict__ do_, float* __restrict__ dqkv) {
  float4 *sq = pool, *sk = sq + CELLS * DG, *sv = sk + CELLS * DG, *sd = sv + CELLS * DG;
  float* rows = (float*)(sd + CELLS * DG);
  const int n = blockIdx.y, h = blockIdx.x;
  const size_t sample = (size_t)n * CELLS;
  const float* from = qkv + sample * 3 * WIDTH + h * D;
  EACH(i, CELLS * DG) {
    const float* at = from + (size_t)(i / DG) * 3 * WIDTH + 4 * (i % DG);
    sq[i] = scaled(*AT4(at), SCALE);
    sk[i] = *AT4(at + WIDTH);
    sv[i] = *AT4(at + 2 * WIDTH);
    sd[i] = *AT4(do_ + (sample + i / DG) * WIDTH + h * D + 4 * (i % DG));
  }
  __syncthreads();
  EACH(i, CELLS) {
    float4 q[DG], d[DG], a[DG];
    float c = 0.0f;
#pragma unroll
    for (int g = 0; g < DG; g++) {
      q[g] = sq[i * DG + g]; d[g] = sd[i * DG + g]; a[g] = zero4();
      const float4 mine = *AT4(o + (sample + i) * WIDTH + h * D + 4 * g);
      ADD_PRODUCTS(c, d[g], mine)
    }
    float most = LOW, z = 0.0f;
    for (int j = 0; j < CELLS; j++) {
      const float s = dot(q, sk + j * DG);
      if (s > most) most = s;
    }
    for (int j = 0; j < CELLS; j++) {
      const float e = expf(dot(q, sk + j * DG) - most);
      z += e;
      const float w = e * (dot(d, sv + j * DG) - c);
#pragma unroll
      for (int g = 0; g < DG; g++) a[g] = added(a[g], w, sk[j * DG + g]);
    }
    const float r = 1.0f / z;
    float* to = dqkv + (sample + i) * 3 * WIDTH + h * D;
#pragma unroll
    for (int g = 0; g < DG; g++) { to[4 * g] = a[g].x * r * SCALE; to[4 * g + 1] = a[g].y * r * SCALE; to[4 * g + 2] = a[g].z * r * SCALE; to[4 * g + 3] = a[g].w * r * SCALE; }
    rows[3 * i] = most; rows[3 * i + 1] = r; rows[3 * i + 2] = c;
  }
  __syncthreads();
  EACH(j, CELLS) {
    float4 k[DG], v[DG], dk[DG], dv[DG];
#pragma unroll
    for (int g = 0; g < DG; g++) { k[g] = sk[j * DG + g]; v[g] = sv[j * DG + g]; dk[g] = zero4(); dv[g] = zero4(); }
    for (int i = 0; i < CELLS; i++) {
      const float p = expf(dot(sq + i * DG, k) - rows[3 * i]) * rows[3 * i + 1];
      const float w = p * (dot(sd + i * DG, v) - rows[3 * i + 2]);
#pragma unroll
      for (int g = 0; g < DG; g++) { dk[g] = added(dk[g], w, sq[i * DG + g]); dv[g] = added(dv[g], p, sd[i * DG + g]); }
    }
    float* to = dqkv + (sample + j) * 3 * WIDTH + h * D;
#pragma unroll
    for (int g = 0; g < DG; g++) {
      to[WIDTH + 4 * g] = dk[g].x; to[WIDTH + 4 * g + 1] = dk[g].y; to[WIDTH + 4 * g + 2] = dk[g].z; to[WIDTH + 4 * g + 3] = dk[g].w;
      to[2 * WIDTH + 4 * g] = dv[g].x; to[2 * WIDTH + 4 * g + 1] = dv[g].y; to[2 * WIDTH + 4 * g + 2] = dv[g].z; to[2 * WIDTH + 4 * g + 3] = dv[g].w;
    }
  }
}
#endif
