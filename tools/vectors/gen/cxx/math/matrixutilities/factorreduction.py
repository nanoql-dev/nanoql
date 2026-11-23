# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""Vectors for QuantLib's factorReduction (ql/math/matrixutilities/factorreduction.hpp, .cpp), which the wheel doesn't
expose, each output computed by the C++ harness: QuantLib's refusals, of a 2 x 3 and a 3 x 2 matrix, and, at maxIters
0 and 1, of the one-factor matrix with loadings (0.9, 0.7, 0.5, 0.3, 0.8) and of 3 x 3 and 10 x 10 correlation
matrices (matrices.cpp's createTestCorrelationMatrix), each of which nanoql's iteration takes more than two passes on.

Left out: QuantLib's loadings (maxIters 2 and above), which it reads from the patched input matrix's first row, not
the principal eigenvector, so they can't check nanoql's (tests/NanoQL.Tests/Divergences/FactorReductionTests.cs); the
zero-first matrix at maxIters 1, which QuantLib returns, the 0/0 of its first loading's change ending its first pass;
and the 1 x 1 matrix, which QuantLib's initial guess divides by 0 into a NaN loading and nanoql refuses
(tests/NanoQL.Tests/Conventions/MatrixUtilityConventionTests.cs).
tests/NanoQL.Tests/Vectors/Cxx/Numerics/MatrixUtilities/FactorReductionCxxVectorTests.cs reads it back."""
import os
import sys

_dir = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(_dir, "vectors.py")):
    _dir = os.path.dirname(_dir)
sys.path.insert(0, _dir)
sys.path.insert(0, os.path.join(_dir, "gen", "math", "matrixutilities"))

import cxx  # noqa: E402
import symmetricschurdecomposition as ssd  # noqa: E402
import vectors as v  # noqa: E402

LOADINGS = [0.9, 0.7, 0.5, 0.3, 0.8]


def one_factor(b):
    """The correlation matrix of one factor with loadings b: b_i b_j off the diagonal, 1 on it."""
    return [[1.0 if i == j else b[i] * b[j] for j in range(len(b))] for i in range(len(b))]


def cases():
    with cxx.connect() as H:
        st = H.settings(H.call("Date(Day,Month,Year)", 22, 11, 2026))
        out = []

        def case(name, m, iters):
            return {"name": name, "inputs": {"settings": st, "matrix": m, "maxIters": iters},
                    "expected": {"loadings": v.attempt(lambda: H.call("factorReduction", m, iters))}}

        out.append(case("2 x 3", [[1.0, 0.5, 0.2], [0.5, 1.0, 0.1]], 25))
        out.append(case("3 x 2", [[1.0, 0.5], [0.5, 1.0], [0.2, 0.1]], 25))
        for name, m in (("one factor", one_factor(LOADINGS)), ("3 x 3", ssd.correlation(3)),
                        ("10 x 10", ssd.correlation(10))):
            for iters in (0, 1):
                out.append(case(f"{name}, maxIters {iters}", m, iters))
        return out


if __name__ == "__main__":
    v.main(__file__, "ql/math/matrixutilities/factorreduction.hpp", cases)
