// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Croatia's All Saints' Day, and the parliamentary election of April 17th, 2024. QuantLib 1.44 has neither
/// (<c>croatia.cpp:30-69</c>); QuantLib's master adds both (#3050, <c>8b6e69b77</c>), with its test case's list widened
/// to 2024 to 2027, which nanoql takes ahead of the pin, as a fix. The list below is upstream's; QuantLib 1.44's lacks
/// April 17th, 2024, and November 1st in 2024 and 2027.
/// </summary>
public class CroatiaUpstreamHolidaysTests
{
    [Fact]
    public void TestCroatia()
    {
        // Upstream: QuantLib's master's testCroatia, for #3050
        Date[] expectedHol =
        [
            new(1, Month.January, 2024),
            new(29, Month.March, 2024),
            new(1, Month.April, 2024),
            new(17, Month.April, 2024),
            new(1, Month.May, 2024),
            new(30, Month.May, 2024),
            new(5, Month.August, 2024),
            new(15, Month.August, 2024),
            new(1, Month.November, 2024),
            new(18, Month.November, 2024),
            new(24, Month.December, 2024),
            new(25, Month.December, 2024),
            new(26, Month.December, 2024),
            new(31, Month.December, 2024),
            new(1, Month.January, 2025),
            new(6, Month.January, 2025),
            new(18, Month.April, 2025),
            new(21, Month.April, 2025),
            new(1, Month.May, 2025),
            new(30, Month.May, 2025),
            new(19, Month.June, 2025),
            new(5, Month.August, 2025),
            new(15, Month.August, 2025),
            new(18, Month.November, 2025),
            new(24, Month.December, 2025),
            new(25, Month.December, 2025),
            new(26, Month.December, 2025),
            new(31, Month.December, 2025),
            new(1, Month.January, 2026),
            new(6, Month.January, 2026),
            new(3, Month.April, 2026),
            new(6, Month.April, 2026),
            new(1, Month.May, 2026),
            new(4, Month.June, 2026),
            new(22, Month.June, 2026),
            new(5, Month.August, 2026),
            new(18, Month.November, 2026),
            new(24, Month.December, 2026),
            new(25, Month.December, 2026),
            new(31, Month.December, 2026),
            new(1, Month.January, 2027),
            new(6, Month.January, 2027),
            new(26, Month.March, 2027),
            new(29, Month.March, 2027),
            new(27, Month.May, 2027),
            new(22, Month.June, 2027),
            new(5, Month.August, 2027),
            new(1, Month.November, 2027),
            new(18, Month.November, 2027),
            new(24, Month.December, 2027),
            new(31, Month.December, 2027),
        ];

        Calendar c = new Croatia();
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2024), new Date(31, Month.December, 2027)));
    }
}
