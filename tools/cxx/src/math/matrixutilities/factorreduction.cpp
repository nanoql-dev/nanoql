// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

// ql/math/matrixutilities/factorreduction.hpp, .cpp: factorReduction, which the wheel doesn't expose.
// "factorReduction" takes (matrix, maxIters), the matrix as its list of rows, and returns the loadings.

#include "convert.hpp"

#include <ql/math/matrix.hpp>
#include <ql/math/matrixutilities/factorreduction.hpp>

#include <vector>

using namespace QuantLib;

namespace harness {

    namespace {

        using Rows = std::vector<std::vector<Real>>;

        Rows rows(const json::value& v) {
            if (!v.is_array())
                throw InvalidParams("expected a matrix's list of rows, got " + json::serialize(v));
            Rows out;
            for (const json::value& row : v.as_array())
                out.push_back(reals(row));
            for (const auto& row : out) {
                if (row.size() != out[0].size())
                    throw InvalidParams("a matrix's rows have one length");
            }
            return out;
        }

        Matrix make(const Rows& r) {
            Matrix m(r.size(), r.empty() ? 0 : r[0].size());
            for (Size i = 0; i < m.rows(); ++i)
                for (Size j = 0; j < m.columns(); ++j)
                    m[i][j] = r[i][j];
            return m;
        }

        const Register unit({
            {"factorReduction",
             [](const Args& a) -> Call {
                 arity(a, 2);
                 Rows m = rows(a[0]);
                 Integer maxIters = integer(a[1]);
                 if (maxIters < 0)
                     throw InvalidParams("maxIters is a Size");
                 return [=] {
                     json::array out;
                     for (Real loading : factorReduction(make(m), Size(maxIters)))
                         out.emplace_back(loading);
                     return json::value(std::move(out));
                 };
             }},
        });

    }

}
