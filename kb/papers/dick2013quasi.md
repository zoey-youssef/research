---
id: dick2013quasi
title: "High-dimensional integration: the quasi-Monte Carlo way"
authors: [Josef Dick, Frances Y. Kuo, Ian H. Sloan]
year: 2013
venue: Acta Numerica 22 (2013), survey article
url: https://doi.org/10.1017/S0962492913000044
arxiv:
doi: 10.1017/S0962492913000044
pdf_sha256: 4a74dcf7d574148d7a78eae81a469a5e25cf6a4cc474ba065a6b659ad6c33ca1
tags: [quasi-monte-carlo, monte-carlo, numerical-integration, low-discrepancy, lattice-rules, digital-nets, survey]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# High-dimensional integration: the quasi-Monte Carlo way

<!-- Read as the authors' copy of the published article,
https://web.maths.unsw.edu.au/~josefdick/preprints/DKS2013_Acta_Num_Version.pdf, linked from
Josef Dick's UNSW page. Page numbers here are PDF pages 1-156; add 132 for the journal's printed
page numbers 133-288. -->

## TL;DR

A survey of quasi-Monte Carlo (QMC): average a function at chosen instead of random points. Where
later or larger groups of variables matter little ("weights"), point sets reach error near 1/n with
a bound free of the dimension; the faster rates for smoother functions have bounds that grow with it.

## Problem

An integral over many variables is estimated by averaging the function at n points. Random points
(Monte Carlo) give error of order n^-1/2 whatever the dimension, which is slow (Thm. 2.1, p. 6,
p. 8). Grids get exponentially worse with dimension (p. 6). QMC chooses the points
deterministically (p. 8); the question the survey answers is when this provably beats random points
in high or infinite dimension, and how to build the points (Abstract).

## Method

### Setup

- The integral is over the unit cube [0,1]^s and the rule is an equal-weight average of the values
  at n points (Abstract, Sec. 2.3, p. 8). Integrals over R^s are first mapped to the cube, for
  example with the inverse cumulative distribution function, after factorising a Gaussian's
  covariance (Cholesky, principal components or Brownian bridge) (Sec. 2.11, pp. 28-30).
- Point families: lattice rules (points {kz/n} for an integer vector z) and digital nets and
  sequences (built digit by digit in base b from generator matrices), with polynomial lattice rules
  as a special case (Sec. 2.4-2.8, pp. 11-23).

### Architecture and sizes

- none (no model).

### Objective

- Worst-case error: the largest integration error over all functions of norm at most 1 in a
  reproducing kernel Hilbert space, a space of functions in which the error has an exact,
  computable formula in the kernel (Def. 3.4, Thm. 3.5, p. 37).
- Randomised versions use the root-mean-square error over a random shift or scrambling of the
  points (Sec. 5.2, pp. 63-64, Sec. 6.2, pp. 99-101).

### Training and compute

- Component-by-component (CBC) construction: choose the generating vector one coordinate at a time,
  minimising the shift-averaged worst-case error (Alg. 5.6, p. 67).
- With the fast Fourier transform, CBC costs O(s n log n) for product weights, against a much
  slower direct search (Sec. 5.5, pp. 77-82). For product-and-order-dependent (POD) weights it
  costs O(n log n s + n s^2) (Sec. 5.6, p. 84). For polynomial lattice rules with n = b^m points
  and product weights it costs O(s m b^m) operations and O(b^m) memory (Sec. 6.5, p. 110).

### Design choices

- Weights: a number gamma_u >= 0 for each subset u of variables says how much that group matters;
  product, finite-order, order-dependent and POD weights are the structured cases (Sec. 4.2,
  pp. 47-50).
- Randomisation: a random shift (lattices) or digital shift or Owen scrambling (nets) keeps the
  structure, gives an unbiased estimate and, over q independent repeats, an error estimate
  (Sec. 2.9, pp. 23-25, Sec. 2.10, pp. 25-27).

## Assumptions

- A1: the integral is over [0,1]^s (or has been mapped there) and the integrand can be evaluated at
  any chosen point; the rule uses equal weights (Abstract, Sec. 2.11, pp. 28-30)
- A2: Monte Carlo comparison: points independent and uniform, f square-integrable (Thm. 2.1, p. 6)
- A3: the integrand lies in a reproducing kernel Hilbert space; a bound is the worst-case error
  times the integrand's norm in that space (Sec. 3.2-3.3, pp. 34-37)
- A4: the space is the weighted anchored or unanchored Sobolev space of smoothness one
  (square-integrable mixed first derivatives) (Sec. 4.2-4.3, pp. 47-51)
- A5: product weights gamma_u = product of gamma_j over j in u (Sec. 4.2, pp. 47-48)
- A6: rank-one lattice rule with a generating vector from CBC and, for randomised bounds, a uniform
  random shift (Sec. 5.2-5.4, pp. 63-70)
- A7: polynomial lattice rule or digital net over Z_b with b prime; for the fast CBC an irreducible
  modulus of degree m (Sec. 6.4-6.5, pp. 103-110)
- A8: higher smoothness: an integer alpha >= 2 with square-integrable mixed derivatives up to order
  alpha in each variable (Sec. 6.6-6.7, pp. 110-115)
- A9: randomisation by Owen's scrambling or affine matrix scrambling of a digital (t,m,s)-net
  (Sec. 6.10-6.12, pp. 120-128)
- A10: square-integrable mixed second derivatives, with the points shifted and then folded by the
  baker's map 1 - |2t - 1| (Sec. 5.9, pp. 89-92)

## Claims

- C1: the Monte Carlo root-mean-square error is exactly sigma(f)/sqrt(n), with sigma^2 the variance
  of f, independent of dimension, and the sample variance estimates it [A2] (Thm. 2.1, p. 6, Eq.
  2.1, p. 8)
- C2: the survey reports from Bakhvalov 1959 that the n^-1/2 rate cannot be improved for general
  square-integrable or continuous functions; faster rates need smoothness [] (p. 8)
- C3: a QMC error is at most a discrepancy of the points (how far from uniform) times a variation
  norm of the integrand (Koksma-Hlawka inequality), in the classical form star discrepancy times
  Hardy-Krause variation [A1] (Thm. 3.9, p. 43, p. 44)
- C4: for a reproducing kernel with a finite integral of K(x,x), the average squared worst-case
  error over random points equals (1/n)(average of K(x,x) minus average of K(x,y)), so point sets at
  least as good as that average exist [A3] (Thm. 3.6, pp. 39-40)
- C5: with product weights, point sets exist whose worst-case error is bounded independently of the
  dimension s if and only if the sum of gamma_j is finite; the sufficient direction is proved with
  the Monte Carlo rate n^-1/2, and the only-if direction is reported from Sloan and Woźniakowski
  [A4, A5] (Thm. 4.1, Lemma 4.2, p. 52, p. 53)
- C6: the survey reports from Sloan and Woźniakowski 1998 that in the unweighted anchored space the
  number of points needed to reduce the initial error by a fixed fraction grows exponentially with s
  [A4] (Lemma 4.3, p. 53)
- C7: the survey reports, without proof here (only-if parts from Novak and Woźniakowski 2001 and
  Sloan and Woźniakowski 2002), that with product weights integration is strongly polynomially
  tractable (cost independent of s), for any algorithm, if and only if the sum of gamma_j is finite,
  and polynomially tractable if and only if limsup of (sum of the first s gamma_j)/log(s+1) is
  finite [A4, A5] (Thm. 4.5, Thm. 4.6, p. 55, p. 58)
- C8: the survey reports from Heinrich et al. 2001 that there exist n points in s dimensions with
  star discrepancy at most C sqrt(s/n), and from Aistleitner 2011 that C = 10 works, so for this
  measure the cost grows only linearly with s with no weights; the survey itself proves a weaker
  bound with an extra square-root log factor, using random points and giving no construction [A1]
  (Sec. 4.6, p. 56, Thm. 4.8, p. 57)
- C9: a CBC-built randomly shifted lattice rule has squared shift-averaged worst-case error at most
  ((1/phi(n)) sum over nonempty u of gamma_u^lambda (2 zeta(2 lambda)/(2 pi^2)^lambda)^|u|)^(1/lambda)
  for every lambda in (1/2, 1] (phi Euler's totient, zeta Riemann's function), so a rate close to
  n^-1; this holds for general weights in the unanchored space, and in the anchored space with an
  added term and, for non-product weights, a modified CBC [A4, A6] (Thm. 5.8, p. 70, Thm. 5.9,
  p. 72)
- C10: the constant in that near-n^-1 rate is independent of s under suitable weight conditions, for
  product weights when the sum of gamma_j^(1/2) is finite [A4, A5, A6] (Sec. 4.4, p. 53, Sec. 5.4,
  p. 70)
- C11: a randomly shifted lattice rule thus has root-mean-square integration error bounded by the
  quantity of C9 to the power 1/2 times the norm of f [A4, A6] (Thm. 5.10, p. 76)
- C12: the survey states without proof that shifting then folding lattice points gives a rate close
  to n^-2 for smoothness two (integrals from Hickernell 2002); higher orders by generalised folding
  or by periodising the integrand carry a dependence on s that the authors consider seemingly
  inevitable or often prohibitive [A10] (Sec. 5.9, p. 92, Sec. 5.10, pp. 92-93)
- C13: CBC-built polynomial lattice rules satisfy the analogous bound, rate close to n^-1, in the
  unanchored space [A4, A7] (Thm. 6.10, pp. 104-105)
- C14: the survey reports from Dick's work that higher-order digital nets, built by interleaving the
  digits of a net in alpha times as many dimensions, give worst-case error of order n^-alpha (log
  n)^(alpha s) for smoothness alpha; the log factor depends on s, and so does the quality parameter
  t = alpha min(m, t' + floor(s(alpha-1)/2)) of the interleaved net, so the factor b^t in the bound
  grows with s too [A7, A8] (Thm. 6.13, p. 115, Thm. 6.17, p. 117)
- C15: a point set randomised by Owen's scrambling gives an unbiased estimator, and a scrambled
  (t,m,s)-net is still such a net with probability one [A9] (Prop. 6.18, Prop. 6.19, pp. 120-122)
- C16: the survey reports from Owen 1997a, 1997b and 1998 that for any square-integrable f the
  variance with a scrambled digital net is at most b^t ((b+1)/(b-1))^s times that of plain Monte
  Carlo with the same number of points, and is asymptotically smaller than Monte Carlo's [A9]
  (Thm. 6.22, p. 125, p. 126)
- C17: the survey reports from Owen 1997a, 1997b and 1998 that for integrands of bounded
  generalised variation of order alpha in (0,1], scrambled-net variance falls like n^-(1+2 alpha) up
  to log factors, against n^-1 for Monte Carlo, and that with only square integrability no better
  rate than Monte Carlo's is obtained [A9] (Thm. 6.25, pp. 127-128, p. 126)
- C18: the survey states without proof (higher-order scrambling, studied in Dick 2011) that
  interleaving the digits of a scrambled net in d times as many dimensions gives variance
  O(n^-(2 min(d,alpha)+1-delta)) for integrands with mixed derivatives up to order alpha, any
  delta > 0 [A8, A9] (Sec. 6.13, pp. 128-129, p. 131)

## Implementation notes

- Error estimate in practice: average q independent random shifts (about 10-50) of an n-point rule;
  the variance of the mean is estimated by sum (Q_k - mean)^2 / (q(q-1)). Compare with Monte Carlo
  at n_MC = q n points (source: Sec. 2.9, pp. 24-25).
- Generating vectors are downloadable from http://www.maths.unsw.edu.au/~fkuo/lattice/ and fast CBC
  code from http://people.cs.kuleuven.be/~dirk.nuyens/fast-cbc/ (source: Sec. 5.11, p. 94; URLs
  as printed in 2013, not checked).
- Extensible or embedded lattice sequences let n grow without discarding earlier points; the
  constant Cools et al. found numerically is at most 1.6 for
  2^10 <= n <= 2^20 and s up to 360 (source: Sec. 5.7, p. 86).
- Full Owen scrambling needs too many stored permutations to be practical; affine matrix
  scrambling (a random lower-triangular matrix and shift per coordinate) keeps the results
  (source: Sec. 6.12, p. 128).
- Which covariance factorisation maps a Gaussian problem to the cube is a choice; in very high
  dimensions factorising can be costly and poorly conditioned (source: Sec. 2.11, p. 30).

## Limitations / open questions

- The guarantees are for integrands with the stated smoothness; the survey's lattice and net theory
  does not cover discontinuous integrands (reader's observation from A4, A8).
- Weights must be chosen for the application so that the integrand's norm is small; the theory does
  not supply them for a given problem (Sec. 7.5, p. 140).
- Higher-order lattice strategies have bounds that grow exponentially in s (Sec. 5, p. 60).
- Infinite-dimensional integration (single-level, multi-level and changing-dimension algorithms,
  with cost depending on the active variables) is treated only briefly, as a fast-moving area
  (Sec. 7, pp. 131-141). Sparse grids are not covered (Sec. 8, p. 142).
- Reader's observation: p. 128 says scrambling improves the rate of the variance to n^-3/2; Thm.
  6.25 gives variance n^-3 at alpha = 1, so n^-3/2 is the root-mean-square rate.

## Related

- related [[veach1995combining]]: both reduce the error of sample-average estimates of integrals; Veach
  chooses how to weight samples from several densities, this survey where to put the points.
- related [[rahimi2007features]]: random Fourier features average random frequencies (a Monte Carlo
  estimate of a kernel); replacing them with QMC points is an obvious idea that neither paper
  treats.
- related [[neal2011hamiltonian]]: Markov chain Monte Carlo handles densities known only up to a
  constant, with dependent samples; this survey needs the problem mapped onto the cube and does not
  discuss Markov chains.
- related [[dick2026korobov]]: on the unweighted star discrepancy of C8, proves that explicit
  Korobov point sets need only quasi-polynomially many points in s and 1/ε
  ([[dick2026korobov#C3]]), with constants far too large for practical sizes.
- related (our setting): untested; low-discrepancy or scrambled points could replace independent
  noise where we average many samples (sampling patterns for rendering or splat jitter, Monte
  Carlo evaluation over randomised start states), and lattice points {kz/n} are computed
  independently per index, which suits GPU kernels. The guarantees need smooth integrands whose
  variables matter unequally; game returns from pixels with PPO are sequential and discontinuous,
  so no gain can be assumed there. No link to long-horizon memory.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->
