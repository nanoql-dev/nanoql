// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// South Korea's 2026 holiday changes: Constitution Day again from 2026, Monday substitutes for it and for Labour Day,
/// the local election of June 3rd, 2026, and a substitute holiday on May 3rd, 2039; and the temporary public holidays
/// of May 6th, 2016, and October 2nd, 2017, in the settlement calendar. QuantLib 1.44 keeps Constitution Day to 2007
/// and has none of 2026's rest (<c>southkorea.cpp:68</c>, <c>:74-75</c>, <c>:191</c>), and holds the two temporary days
/// as the exchange's alone (<c>:290-291</c>); QuantLib's master adds 2026's (#3037, <c>a912259e3</c>), with the dates
/// in both test cases' lists to 2050, and moves the two days to the settlement calendar (#3170, <c>a51d49032</c>), with
/// them in the settlement case's list, which nanoql takes ahead of the pin, as a fix. The dates below are upstream's
/// added lines, 2026's the same in both lists; QuantLib 1.44 holds each of 2026's a business day.
/// </summary>
public class SouthKoreaUpstreamHolidaysTests
{
    private static readonly Date[] Added =
    [
        new(3, Month.June, 2026), // local election
        new(17, Month.July, 2026), // Constitution Day
        new(3, Month.May, 2027), // Labour Day substitute
        new(19, Month.July, 2027), // Constitution Day substitute
        new(17, Month.July, 2028),
        new(17, Month.July, 2029),
        new(17, Month.July, 2030),
        new(17, Month.July, 2031),
        new(3, Month.May, 2032),
        new(19, Month.July, 2032),
        new(2, Month.May, 2033),
        new(18, Month.July, 2033),
        new(17, Month.July, 2034),
        new(17, Month.July, 2035),
        new(17, Month.July, 2036),
        new(17, Month.July, 2037),
        new(3, Month.May, 2038),
        new(19, Month.July, 2038),
        new(3, Month.May, 2039),
        new(18, Month.July, 2039),
        new(17, Month.July, 2040),
        new(17, Month.July, 2041),
        new(17, Month.July, 2042),
        new(17, Month.July, 2043),
        new(2, Month.May, 2044),
        new(18, Month.July, 2044),
        new(17, Month.July, 2045),
        new(17, Month.July, 2046),
        new(17, Month.July, 2047),
        new(17, Month.July, 2048),
        new(3, Month.May, 2049),
        new(19, Month.July, 2049),
        new(2, Month.May, 2050),
        new(18, Month.July, 2050),
    ];

    [Theory]
    [InlineData(SouthKoreaMarket.Settlement)]
    [InlineData(SouthKoreaMarket.KRX)]
    public void TheAddedDatesAreHolidays(SouthKoreaMarket market)
    {
        // Upstream: QuantLib's master's lines for #3037 (calendars.cpp's testSouthKoreanSettlement and
        // testKoreaStockExchange)
        var c = new SouthKorea(market);
        foreach (Date date in Added)
        {
            Assert.True(c.IsHoliday(date), $"{date}");
        }
    }

    [Theory]
    [InlineData(SouthKoreaMarket.Settlement)] // 1.44: business days
    [InlineData(SouthKoreaMarket.KRX)] // holidays in 1.44 too
    public void TheTemporaryHolidaysOf2016And2017(SouthKoreaMarket market)
    {
        // Upstream: QuantLib's master's lines for #3170 (calendars.cpp's testSouthKoreanSettlement)
        var c = new SouthKorea(market);
        Assert.True(c.IsHoliday(new Date(6, Month.May, 2016)));
        Assert.True(c.IsHoliday(new Date(2, Month.October, 2017)));
    }
}
