// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Serbia's Orthodox Easter, Labour Day's second day, and the working day after a holiday on a Sunday. QuantLib 1.44
/// takes Western Easter, lacks May 2nd, and moves Statehood Day to February 17th only when both its days fall on a
/// weekend (<c>serbia.cpp:30-63</c>); QuantLib's master follows Orthodox Easter, adds May 2nd and moves each of four
/// holidays from a Sunday (#3051, <c>8e321c4de</c>), with its test case rewritten for 2024 to 2027, which nanoql takes
/// ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class SerbiaUpstreamHolidaysTests
{
    [Fact]
    public void TestSerbia()
    {
        // Upstream: QuantLib's master's testSerbia, for #3051
        // 2024 to 2026 as in the BELEX trading calendars (without BELEX's one-off
        // closures); 2027 from the rules; 1.44's list follows Western Easter and lacks May 2nd and the moved days
        Date[] expectedHol =
        [
            new(1, Month.January, 2024),
            new(2, Month.January, 2024),
            new(15, Month.February, 2024),
            new(16, Month.February, 2024),
            new(1, Month.May, 2024),
            new(2, Month.May, 2024),
            new(3, Month.May, 2024),
            new(6, Month.May, 2024),
            new(11, Month.November, 2024),
            new(31, Month.December, 2024),
            new(1, Month.January, 2025),
            new(2, Month.January, 2025),
            new(7, Month.January, 2025),
            new(17, Month.February, 2025),
            new(18, Month.April, 2025),
            new(21, Month.April, 2025),
            new(1, Month.May, 2025),
            new(2, Month.May, 2025),
            new(11, Month.November, 2025),
            new(31, Month.December, 2025),
            new(1, Month.January, 2026),
            new(2, Month.January, 2026),
            new(7, Month.January, 2026),
            new(16, Month.February, 2026),
            new(17, Month.February, 2026),
            new(10, Month.April, 2026),
            new(13, Month.April, 2026),
            new(1, Month.May, 2026),
            new(11, Month.November, 2026),
            new(31, Month.December, 2026),
            new(1, Month.January, 2027),
            new(7, Month.January, 2027),
            new(15, Month.February, 2027),
            new(16, Month.February, 2027),
            new(30, Month.April, 2027),
            new(3, Month.May, 2027),
            new(4, Month.May, 2027),
            new(11, Month.November, 2027),
            new(31, Month.December, 2027),
        ];

        Calendar c = new Serbia();
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2024), new Date(31, Month.December, 2027)));

        // holidays on a Sunday moved to the first following working day; 1.44: business days
        Assert.True(c.IsHoliday(new Date(3, Month.May, 2016)));
        Assert.True(c.IsHoliday(new Date(3, Month.January, 2017)));
        Assert.True(c.IsHoliday(new Date(12, Month.November, 2018)));
        Assert.True(c.IsHoliday(new Date(3, Month.January, 2022)));
        Assert.True(c.IsHoliday(new Date(3, Month.May, 2022)));
        Assert.True(c.IsHoliday(new Date(3, Month.January, 2023)));
    }
}
