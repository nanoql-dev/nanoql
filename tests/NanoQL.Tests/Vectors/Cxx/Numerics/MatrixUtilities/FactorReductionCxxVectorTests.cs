// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Numerics;
using NanoQL.Tests.Harness;

namespace NanoQL.Tests.Vectors;

/// <summary>
/// The C++ harness's factorReduction vectors, <c>tests/vectors/cxx/math/matrixutilities/factorreduction.json</c>:
/// <see cref="FactorReductionFunctions.FactorReduction"/>, which the wheel doesn't expose, on QuantLib's refusals, of
/// matrices that aren't square and, at maxIters 0 and 1, of matrices nanoql's iteration takes more than two passes on.
/// QuantLib's loadings aren't checked here: it reads them from the patched matrix's first row
/// (<c>Divergences/FactorReductionTests.cs</c>).
/// </summary>
[Trait("Oracle", "QuantLib")]
public class FactorReductionCxxVectorTests
{
    [Fact]
    public void FactorReductionCxxVector()
    {
        var file = VectorFile.Load("cxx/math/matrixutilities/factorreduction");
        var check = new VectorAssert(file);
        foreach (VectorCase c in file.Cases)
        {
            Matrix m = MatrixVectorTests.FromRows(c.Input("matrix"));
            int maxIters = c.Int("maxIters");
            check.Output(c, "loadings", () => FactorReductionFunctions.FactorReduction(m, maxIters).ToArray());
        }

        TestContext.Current.TestOutputHelper?.WriteLine(
            $"cxx/math/matrixutilities/factorreduction: bit-identical {check.BitIdentical} of {check.Reals} real "
            + "outputs");
        check.Complete();
    }
}
