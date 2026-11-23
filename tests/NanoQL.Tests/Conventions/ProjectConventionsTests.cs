// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using System.Reflection;
using System.Text.Json;

namespace NanoQL.Tests.Conventions;

/// <summary>The project's conventions that no other test exercises: the aliases, the assembly metadata, sealing.</summary>
public class ProjectConventionsTests
{
    [Fact]
    public void TheLibrarysAliasesReachTheTestProject()
    {
        // Types.cs is linked into the test project, so ported tests keep QuantLib's type names.
        Assert.Equal(typeof(double), typeof(Real));
        Assert.Equal(typeof(double), typeof(Rate));
        Assert.Equal(typeof(double), typeof(Spread));
        Assert.Equal(typeof(double), typeof(DiscountFactor));
        Assert.Equal(typeof(double), typeof(Volatility));
        Assert.Equal(typeof(double), typeof(Probability));
        Assert.Equal(typeof(int), typeof(Size));
        Assert.Equal(typeof(int), typeof(Integer));
        Assert.Equal(typeof(int), typeof(Natural));
        Assert.Equal(typeof(long), typeof(BigInteger));
    }

    [Fact]
    public void TheAssemblyRecordsTheQuantLibVersion()
    {
        // The name table's pins, copied beside the test assembly: pin, and previousPin while a move to a new QuantLib
        // release is open. The library records their versions, v1.44's as 1.44.
        using JsonDocument table = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "tools", "porting-map.json")));
        string pin = table.RootElement.GetProperty("pin").GetString()!;
        string? previous = table.RootElement.TryGetProperty("previousPin", out JsonElement p) ? p.GetString() : null;
        List<AssemblyMetadataAttribute> metadata =
            [.. typeof(NanoQLException).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>()];

        Assert.Equal(Version(pin), Assert.Single(metadata, a => a.Key == "QuantLibVersion").Value);
        Assert.Equal(
            previous is null ? null : Version(previous),
            metadata.SingleOrDefault(a => a.Key == "QuantLibPreviousVersion")?.Value);
    }

    [Fact]
    public void NanoQLExceptionIsSealed()
    {
        Assert.True(typeof(NanoQLException).IsSealed);
    }

    private static string Version(string pin) => pin.StartsWith('v') ? pin[1..] : pin;
}
