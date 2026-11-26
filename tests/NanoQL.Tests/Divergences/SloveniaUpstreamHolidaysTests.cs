// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Slovenia's Preseren Day, Day of Uprising Against Occupation and Remembrance Day, and the public holiday after the
/// floods of August 14th, 2023. QuantLib 1.44 has none of them (<c>slovenia.cpp:30-64</c>); QuantLib's master adds
/// them (#3049, <c>e3c43d39b</c>), with its test case's list widened to 2023 to 2027, which nanoql takes ahead of the
/// pin, as a fix. The list below is upstream's; QuantLib 1.44's lacks February 8th, April 27th and November 1st in each
/// year they fall on a weekday, and August 14th, 2023.
/// </summary>
public class SloveniaUpstreamHolidaysTests
{
    [Fact]
    public void TestSlovenia()
    {
        // Upstream: QuantLib's master's testSlovenia, for #3049
        Date[] expectedHol =
        [
            new(2, Month.January, 2023),
            new(8, Month.February, 2023),
            new(7, Month.April, 2023),
            new(10, Month.April, 2023),
            new(27, Month.April, 2023),
            new(1, Month.May, 2023),
            new(2, Month.May, 2023),
            new(14, Month.August, 2023),
            new(15, Month.August, 2023),
            new(31, Month.October, 2023),
            new(1, Month.November, 2023),
            new(25, Month.December, 2023),
            new(26, Month.December, 2023),
            new(1, Month.January, 2024),
            new(2, Month.January, 2024),
            new(8, Month.February, 2024),
            new(29, Month.March, 2024),
            new(1, Month.April, 2024),
            new(1, Month.May, 2024),
            new(2, Month.May, 2024),
            new(25, Month.June, 2024),
            new(15, Month.August, 2024),
            new(31, Month.October, 2024),
            new(1, Month.November, 2024),
            new(24, Month.December, 2024),
            new(25, Month.December, 2024),
            new(26, Month.December, 2024),
            new(31, Month.December, 2024),
            new(1, Month.January, 2025),
            new(2, Month.January, 2025),
            new(18, Month.April, 2025),
            new(21, Month.April, 2025),
            new(1, Month.May, 2025),
            new(2, Month.May, 2025),
            new(25, Month.June, 2025),
            new(15, Month.August, 2025),
            new(31, Month.October, 2025),
            new(24, Month.December, 2025),
            new(25, Month.December, 2025),
            new(26, Month.December, 2025),
            new(31, Month.December, 2025),
            new(1, Month.January, 2026),
            new(2, Month.January, 2026),
            new(3, Month.April, 2026),
            new(6, Month.April, 2026),
            new(27, Month.April, 2026),
            new(1, Month.May, 2026),
            new(25, Month.June, 2026),
            new(24, Month.December, 2026),
            new(25, Month.December, 2026),
            new(31, Month.December, 2026),
            new(1, Month.January, 2027),
            new(8, Month.February, 2027),
            new(26, Month.March, 2027),
            new(29, Month.March, 2027),
            new(27, Month.April, 2027),
            new(25, Month.June, 2027),
            new(1, Month.November, 2027),
            new(24, Month.December, 2027),
            new(31, Month.December, 2027),
        ];

        Calendar c = new Slovenia();
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2023), new Date(31, Month.December, 2027)));
    }
}
