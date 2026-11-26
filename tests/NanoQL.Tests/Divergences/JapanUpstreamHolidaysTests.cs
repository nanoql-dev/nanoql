// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Japan's equinoxes across a non-leap century and its Golden Week by year. QuantLib 1.44 adds the century years to its
/// count of leap years where it should subtract them, which moves the equinoxes from 2100; holds May 4th a holiday in
/// every year; and observes May 6th as a substitute on any Monday, Tuesday or Wednesday (<c>japan.cpp:46</c>,
/// <c>:81-87</c>). QuantLib's master corrects the count, makes May 4th a holiday from 1986 (a Monday substitute from
/// 1973) and the substitutes follow the holiday laws of 1973 and 2007 (#3033, <c>6fc278bcf</c>), with two new test
/// cases, which nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are
/// recorded beside them.
/// </summary>
public class JapanUpstreamHolidaysTests
{
    [Fact]
    public void TestJapanEquinoxes()
    {
        // Upstream: QuantLib's master's testJapanEquinoxes, for #3033
        Calendar calendar = new Japan();

        // 1.44: business days from September 23rd, 2100
        Date[] holidays =
        [
            new(20, Month.March, 2099), new(23, Month.September, 2099),
            new(20, Month.March, 2100), new(23, Month.September, 2100),
            new(21, Month.March, 2101), new(23, Month.September, 2101),
            new(20, Month.March, 2104), new(23, Month.September, 2104),
            new(20, Month.March, 2199), new(23, Month.September, 2199),
        ];
        foreach (Date date in holidays)
        {
            Assert.True(calendar.IsHoliday(date), $"{date} should be a holiday");
        }

        // 1.44: March 18th and September 21st, 2100, March 18th and September 22nd, 2104, holidays
        Date[] businessDays =
        [
            new(18, Month.March, 2100), new(19, Month.March, 2100),
            new(21, Month.September, 2100), new(22, Month.September, 2100),
            new(22, Month.March, 2101),
            new(18, Month.March, 2104), new(19, Month.March, 2104), new(22, Month.September, 2104),
        ];
        foreach (Date date in businessDays)
        {
            Assert.True(calendar.IsBusinessDay(date), $"{date} should be a business day");
        }
    }

    [Fact]
    public void TestJapanGoldenWeek()
    {
        // Upstream: QuantLib's master's testJapanGoldenWeek, for #3033
        // Holiday-law amendments effective April 12, 1973, December 27, 1985,
        // and January 1, 2007:
        // https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/houritsu/07119730412010.htm
        // https://www.shugiin.go.jp/Internet/itdb_housei.nsf/html/houritsu/10319851227103.htm
        // https://www.shugiin.go.jp/internet/itdb_housei.nsf/html/housei/16220050520043.htm
        Calendar calendar = new Japan();

        // holidays in both
        Date[] holidays =
        [
            new(4, Month.May, 1981), // Monday substitute for Constitution Memorial Day
            new(4, Month.May, 1986), // Sunday before the first weekday holiday under the 1985 amendment
            new(4, Month.May, 1987), // Monday substitute, before the first additional weekday holiday
            new(4, Month.May, 1988), // First additional weekday holiday under the 1985 amendment
            new(4, Month.May, 2006), // Holiday between Constitution Memorial Day and Children's Day
            new(4, Month.May, 2007), // Greenery Day
            new(6, Month.May, 1974), // Monday substitute for Children's Day under the 1973 amendment
            new(6, Month.May, 1985), // Monday substitute before the 2007 amendment
            new(6, Month.May, 2002), // Monday substitute before the 2007 amendment
            new(6, Month.May, 2008), // Tuesday substitute for Greenery Day
            new(6, Month.May, 2009), // Wednesday substitute for Constitution Memorial Day
            new(6, Month.May, 2013), // Monday substitute after the 2007 amendment
        ];
        foreach (Date date in holidays)
        {
            Assert.True(calendar.IsHoliday(date), $"{date} should be a holiday");
        }

        // 1.44: holidays, but May 6th, 2010
        Date[] businessDays =
        [
            new(4, Month.May, 1970), // Monday before substitute holidays were introduced
            new(4, Month.May, 1982), // Tuesday before the 1985 amendment
            new(4, Month.May, 1983), // Wednesday before the 1985 amendment
            new(4, Month.May, 1984), // Friday before the 1985 amendment
            new(6, Month.May, 1968), // Monday before substitute holidays were introduced
            new(6, Month.May, 1986), // Tuesday before the 2007 amendment
            new(6, Month.May, 1987), // Wednesday before the 2007 amendment
            new(6, Month.May, 1997), // Tuesday before the 2007 amendment
            new(6, Month.May, 1998), // Wednesday before the 2007 amendment
            new(6, Month.May, 2003), // Tuesday before the 2007 amendment
            new(6, Month.May, 2010), // Thursday after the 2007 amendment
        ];
        foreach (Date date in businessDays)
        {
            Assert.True(calendar.IsBusinessDay(date), $"{date} should be a business day");
        }
    }
}
