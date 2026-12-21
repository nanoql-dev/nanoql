// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;
using NanoQL.Utilities;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Long strings given to the period parser. QuantLib 1.44's <c>PeriodParser::parse</c> has no limit on the string's
/// length and copies what is left of it at each period, or at each pass where no unit letter is left
/// (<c>dataparsers.cpp:47-55</c>), so its time grows with the square of the length. QuantLib 1.44.1 refuses a string of
/// more than 50 characters, and one with no unit left at once (#3213, <c>fd8139934</c>), which nanoql takes ahead of
/// the pin, as a fix. On a string of 2 to 50 characters the fix changes no answer, only a refusal's text; upstream's
/// new one lacks the space before the rest of the string.
/// </summary>
public class PeriodParserLengthTests
{
    [Fact]
    public void AStringOfFiftyCharactersIsTheLongestRead()
    {
        // twenty-five and twenty-six times "1D"; QuantLib 1.44: 25D and 26D
        string fifty = string.Concat(Enumerable.Repeat("1D", 25));
        Assert.Equal(50, fifty.Length);
        Assert.Equal(new Period(25, TimeUnit.Days), PeriodParser.Parse(fifty));
        Refused(fifty + "1D", "period string length can be at most 50");

        // 50 and 51 characters, one period; QuantLib 1.44: 1D and 1D
        Assert.Equal(new Period(1, TimeUnit.Days), PeriodParser.Parse(new string('0', 48) + "1D"));
        Refused(new string('0', 49) + "1D", "period string length can be at most 50");
    }

    [Fact]
    public void ALongStringIsRefusedBeforeItIsRead()
    {
        // QuantLib 1.44 walks each of these to its end: the first two are refused there ("unknown '...' unit"), and the
        // third is 100,000D
        string[] strings =
        [
            new('1', 200_000), new('D', 200_000), string.Concat(Enumerable.Repeat("1D", 100_000)),
        ];
        foreach (string s in strings)
        {
            Refused(s, "period string length can be at most 50");
        }
    }

    [Fact]
    public void AStringWithNoUnitLeftIsRefusedThere()
    {
        // QuantLib 1.44: "unknown '5X' unit", after a pass for each character
        Refused("5X", "no units found while parsing 5X");
        Refused("1Y6", "no units found while parsing 6");
        Refused(new string('1', 50), "no units found while parsing 1");
    }

    private static void Refused(string s, string message)
    {
        ArgumentException e = Assert.Throws<ArgumentException>(() => PeriodParser.Parse(s));
        Assert.Equal("str", e.ParamName);
        Assert.StartsWith(message, e.Message, StringComparison.Ordinal);
    }
}
