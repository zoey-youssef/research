// Attention over cells [sample, cell, channel] in fp32: the scores, their softmax and the weighted sum of the values in one
// kernel, and their gradients in another (attention.py). One program a kernel: KERNEL_<kind> chooses it and NAME names it. Set by
// attention.py: CELLS (cells a sample), HEADS, D (a head's channels), SCALE.
//
// grid = (heads, samples). Every sum is added up in an order that the threads' number doesn't change.

#define LOW __int_as_float(0xff800000)  // -infinity
#define EACH(I, N) for (int I = threadIdx.x; I < (N); I += blockDim.x)
#define ADD_PRODUCTS(A, P, Q) { A = fmaf(P.x, Q.x, A); A = fmaf(P.y, Q.y, A); A = fmaf(P.z, Q.z, A); A = fmaf(P.w, Q.w, A); }
#ifndef AT4  // four floats at a pointer that attention.py keeps at a multiple of 16 bytes
#define AT4(P) ((const float4*)(P))
#endif

extern __shared__ float4 pool[];

static __device__ __forceinline__ float4 zero4() { return make_float4(0.0f, 0.0f, 0.0f, 0.0f); }
static __device__ __forceinline__ float4 scaled(float4 v, float s) { return make_float4(v.x * s, v.y * s, v.z * s, v.w * s); }
// a + s * v
static __device__ __forceinline__ float4 added(float4 a, float s, float4 v) { return make_float4(fmaf(s, v.x, a.x), fmaf(s, v.y, a.y), fmaf(s, v.z, a.z), fmaf(s, v.w, a.w)); }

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
