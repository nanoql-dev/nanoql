// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Malta's weekend, January 2nd and Sette Giugno. QuantLib 1.44 makes Friday and Saturday the weekend and has neither
/// day (<c>malta.cpp:30-32</c>, <c>:34-79</c>); QuantLib's master takes Saturday and Sunday and adds both days (#3048,
/// <c>8296bd2f1</c>), with its test case rewritten for 2024 to 2027, which nanoql takes ahead of the pin, as a fix.
/// The lines below are upstream's; QuantLib 1.44's list holds every Friday and lacks January 2nd and June 7th.
/// </summary>
public class MaltaUpstreamHolidaysTests
{
    [Fact]
    public void TestMalta()
    {
        // Upstream: QuantLib's master's testMalta, for #3048
        Calendar c = new Malta();

        Assert.True(c.IsWeekend(Weekday.Saturday));
        Assert.True(c.IsWeekend(Weekday.Sunday));
        Assert.True(!c.IsWeekend(Weekday.Friday));

        // 2024 to 2026 as in the MSE trading calendars; 2027 from the rules
        Date[] expectedHol =
        [
            new(1, Month.January, 2024),
            new(2, Month.January, 2024),
            new(19, Month.March, 2024),
            new(29, Month.March, 2024),
            new(1, Month.April, 2024),
            new(1, Month.May, 2024),
            new(7, Month.June, 2024),
            new(15, Month.August, 2024),
            new(13, Month.December, 2024),
            new(24, Month.December, 2024),
            new(25, Month.December, 2024),
            new(26, Month.December, 2024),
            new(31, Month.December, 2024),
            new(1, Month.January, 2025),
            new(2, Month.January, 2025),
            new(10, Month.February, 2025),
            new(19, Month.March, 2025),
            new(31, Month.March, 2025),
            new(18, Month.April, 2025),
            new(21, Month.April, 2025),
            new(1, Month.May, 2025),
            new(15, Month.August, 2025),
            new(8, Month.September, 2025),
            new(8, Month.December, 2025),
            new(24, Month.December, 2025),
            new(25, Month.December, 2025),
            new(26, Month.December, 2025),
            new(31, Month.December, 2025),
            new(1, Month.January, 2026),
            new(2, Month.January, 2026),
            new(10, Month.February, 2026),
            new(19, Month.March, 2026),
            new(31, Month.March, 2026),
            new(3, Month.April, 2026),
            new(6, Month.April, 2026),
            new(1, Month.May, 2026),
            new(29, Month.June, 2026),
            new(8, Month.September, 2026),
            new(21, Month.September, 2026),
            new(8, Month.December, 2026),
            new(24, Month.December, 2026),
            new(25, Month.December, 2026),
            new(31, Month.December, 2026),
            new(1, Month.January, 2027),
            new(10, Month.February, 2027),
            new(19, Month.March, 2027),
            new(26, Month.March, 2027),
            new(29, Month.March, 2027),
            new(31, Month.March, 2027),
            new(7, Month.June, 2027),
            new(29, Month.June, 2027),
            new(8, Month.September, 2027),
            new(21, Month.September, 2027),
            new(8, Month.December, 2027),
            new(13, Month.December, 2027),
            new(24, Month.December, 2027),
            new(31, Month.December, 2027),
        ];

        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2024), new Date(31, Month.December, 2027)));
    }
}
