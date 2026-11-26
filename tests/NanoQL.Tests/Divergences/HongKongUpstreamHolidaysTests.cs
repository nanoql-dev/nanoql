// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Hong Kong's 2027 holidays, December 27th when Christmas falls on a weekend, and three earlier years' corrections.
/// QuantLib 1.44's year-by-year data end in 2026, list December 27th in 2011 and 2016 alone, hold May 10th, 2012 a
/// holiday where Buddha's birthday fell on a Saturday, and miss three holidays moved to the next day not already one
/// (<c>hongkong.cpp:63</c>, <c>:177-196</c>, <c>:258-270</c>, <c>:304</c>, <c>:333</c>, <c>:417</c>); QuantLib's
/// master adds the rule, the 2027 data and the corrections (#3039, <c>1263cfae5</c>), with thirty-one new test lines,
/// which nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are recorded
/// beside them.
/// </summary>
public class HongKongUpstreamHolidaysTests
{
    [Fact]
    public void TheRuleThe2027DataAndTheCorrections()
    {
        // Upstream: QuantLib's master's lines for #3039 (calendars.cpp's testHongKong)
        Calendar calendar = new HongKong(HongKongMarket.HKEx);

        // the historical list's 2012 entry, January 23rd in place of May 10th: a holiday in both
        Assert.True(calendar.IsHoliday(new Date(23, Month.January, 2012)));

        // Buddha's birthday was on Saturday, April 28th, 2012; 1.44: a holiday
        Assert.True(calendar.IsBusinessDay(new Date(10, Month.May, 2012)));

        // holidays moved to the next day not already a holiday; 1.44: business days
        Date[] substitutes = [new(2, Month.October, 2012), new(13, Month.May, 2019), new(6, Month.April, 2021)];
        foreach (Date date in substitutes)
        {
            Assert.True(calendar.IsHoliday(date), $"{date}");
        }

        // December 27th is a holiday when Christmas falls on a weekend; 1.44: business days, but in 2011 and 2016
        Date[] afterChristmas =
        [
            new(27, Month.December, 2004), new(27, Month.December, 2005), new(27, Month.December, 2010),
            new(27, Month.December, 2011), new(27, Month.December, 2016), new(27, Month.December, 2021),
            new(27, Month.December, 2022), new(27, Month.December, 2027),
        ];
        foreach (Date date in afterChristmas)
        {
            Assert.True(calendar.IsHoliday(date), $"{date}");
        }

        Assert.True(calendar.IsBusinessDay(new Date(28, Month.December, 2026))); // Christmas on Friday

        // 1.44's list lacks all but January 1st, March 26th and 29th, July 1st and October 1st
        Date[] expected2027 =
        [
            new(1, Month.January, 2027), new(8, Month.February, 2027), new(9, Month.February, 2027),
            new(26, Month.March, 2027), new(29, Month.March, 2027), new(5, Month.April, 2027),
            new(13, Month.May, 2027), new(9, Month.June, 2027), new(1, Month.July, 2027),
            new(16, Month.September, 2027), new(1, Month.October, 2027), new(8, Month.October, 2027),
            new(27, Month.December, 2027),
        ];
        Assert.Equal(
            expected2027,
            calendar.HolidayList(new Date(1, Month.January, 2027), new Date(31, Month.December, 2027)));
    }
}
