// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// The Philippines' additional special days of 2027, All Souls' Day and Christmas Eve. QuantLib 1.44 tabulates 2027's
/// predictable festivals alone, the year's proclamation not yet issued (<c>philippines.cpp:91-94</c>); QuantLib's
/// master adds the two days that fall on weekdays (#3223, <c>e826a7c30</c>), with 2027 in the test case's list, which
/// nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are recorded beside
/// them.
/// </summary>
public class PhilippinesUpstreamHolidaysTests
{
    [Fact]
    public void TheHolidaysOf2024To2027()
    {
        // Upstream: QuantLib's master's testPhilippines, with #3223's lines; 1.44 lacks November 2nd and December 24th,
        // 2027
        Date[] expectedHol =
        [
            // 2024
            new(1, Month.January, 2024), // New Year's Day
            new(9, Month.February, 2024), // Additional special (non-working) day
            // Saturday: {10, February, 2024},  // Chinese New Year
            new(28, Month.March, 2024), // Maundy Thursday
            new(29, Month.March, 2024), // Good Friday
            // Saturday: {30, March, 2024},     // Black Saturday
            new(9, Month.April, 2024), // Araw ng Kagitingan
            new(10, Month.April, 2024), // Eid'l Fitr
            new(1, Month.May, 2024), // Labor Day
            new(12, Month.June, 2024), // Independence Day
            new(17, Month.June, 2024), // Eid'l Adha
            new(24, Month.July, 2024), // Exchange closed by Typhoon Carina
            new(23, Month.August, 2024), // Ninoy Aquino Day, moved from August 21st
            new(26, Month.August, 2024), // National Heroes Day
            new(1, Month.November, 2024), // All Saints' Day
            // Saturday: {2, November, 2024},   // All Souls' Day
            // Saturday: {30, November, 2024},  // Bonifacio Day
            // Sunday: {8, December, 2024},     // Immaculate Conception
            new(24, Month.December, 2024), // Christmas Eve
            new(25, Month.December, 2024), // Christmas Day
            new(30, Month.December, 2024), // Rizal Day
            new(31, Month.December, 2024), // Last Day of the Year

            // 2025
            new(1, Month.January, 2025), // New Year's Day
            new(29, Month.January, 2025), // Chinese New Year
            new(1, Month.April, 2025), // Eid'l Fitr
            new(9, Month.April, 2025), // Araw ng Kagitingan
            new(17, Month.April, 2025), // Maundy Thursday
            new(18, Month.April, 2025), // Good Friday
            // Saturday: {19, April, 2025},     // Black Saturday
            new(1, Month.May, 2025), // Labor Day
            new(12, Month.May, 2025), // National and local elections
            new(6, Month.June, 2025), // Eid'l Adha
            new(12, Month.June, 2025), // Independence Day
            // Sunday: {27, July, 2025},        // Iglesia ni Cristo anniversary
            new(21, Month.August, 2025), // Ninoy Aquino Day
            new(25, Month.August, 2025), // National Heroes Day
            new(31, Month.October, 2025), // Additional special (non-working) day
            // Saturday: {1, November, 2025},   // All Saints' Day
            // Sunday: {30, November, 2025},    // Bonifacio Day
            new(8, Month.December, 2025), // Immaculate Conception
            new(24, Month.December, 2025), // Christmas Eve
            new(25, Month.December, 2025), // Christmas Day
            new(30, Month.December, 2025), // Rizal Day
            new(31, Month.December, 2025), // Last Day of the Year

            // 2026
            new(1, Month.January, 2026), // New Year's Day
            new(17, Month.February, 2026), // Chinese New Year
            new(20, Month.March, 2026), // Eid'l Fitr
            new(2, Month.April, 2026), // Maundy Thursday
            new(3, Month.April, 2026), // Good Friday
            // Saturday: {4, April, 2026},      // Black Saturday
            new(9, Month.April, 2026), // Araw ng Kagitingan
            new(1, Month.May, 2026), // Labor Day
            new(27, Month.May, 2026), // Eid'l Adha
            new(12, Month.June, 2026), // Independence Day
            new(21, Month.August, 2026), // Ninoy Aquino Day
            new(31, Month.August, 2026), // National Heroes Day
            // Sunday: {1, November, 2026},     // All Saints' Day
            new(2, Month.November, 2026), // All Souls' Day
            new(30, Month.November, 2026), // Bonifacio Day
            new(8, Month.December, 2026), // Immaculate Conception
            new(24, Month.December, 2026), // Christmas Eve
            new(25, Month.December, 2026), // Christmas Day
            new(30, Month.December, 2026), // Rizal Day
            new(31, Month.December, 2026), // Last Day of the Year

            // 2027
            new(1, Month.January, 2027), // New Year's Day
            // Saturday: {6, February, 2027},   // Chinese New Year
            new(10, Month.March, 2027), // Eid'l Fitr (date still to be proclaimed)
            new(25, Month.March, 2027), // Maundy Thursday
            new(26, Month.March, 2027), // Good Friday
            // Saturday: {27, March, 2027},     // Black Saturday
            new(9, Month.April, 2027), // Araw ng Kagitingan
            // Saturday: {1, May, 2027},        // Labor Day
            new(17, Month.May, 2027), // Eid'l Adha (date still to be proclaimed)
            // Saturday: {12, June, 2027},      // Independence Day
            // Saturday: {21, August, 2027},    // Ninoy Aquino Day
            new(30, Month.August, 2027), // National Heroes Day
            new(1, Month.November, 2027), // All Saints' Day
            new(2, Month.November, 2027), // All Souls' Day
            new(30, Month.November, 2027), // Bonifacio Day
            new(8, Month.December, 2027), // Immaculate Conception
            new(24, Month.December, 2027), // Christmas Eve
            // Saturday: {25, December, 2027},  // Christmas Day
            new(30, Month.December, 2027), // Rizal Day
            new(31, Month.December, 2027), // Last Day of the Year
        ];

        Calendar c = new Philippines();
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2024), new Date(31, Month.December, 2027)));

        // The EDSA anniversary is a special working day in 2027 (a business day in 1.44 too).
        Assert.True(c.IsBusinessDay(new Date(25, Month.February, 2027)));
    }
}
