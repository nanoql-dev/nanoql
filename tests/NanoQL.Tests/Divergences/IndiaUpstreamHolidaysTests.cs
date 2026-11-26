// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// India's 2024 and 2025 stock exchange clearing holidays. QuantLib 1.44's data for the two years lack six of them,
/// Id-E-Milad's moved days among them (<c>india.cpp:418</c>, <c>:454</c>); QuantLib's master adds them (#3022,
/// <c>679ef90ed</c>), with twenty-eight new test lines, which nanoql takes ahead of the pin, as a fix. The lines below
/// are upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class IndiaUpstreamHolidaysTests
{
    [Fact]
    public void TheClearingHolidaysOf2024And2025()
    {
        // Upstream: QuantLib's master's lines for #3022 (calendars.cpp's testIndia)
        Calendar c = new India(IndiaMarket.NSE);

        // 2025, from NSE Clearing circular NCL/CMPT/65916 and the later
        // addition of September 8th (NCL/CMPT/70039); 1.44's list lacks April 1st, August 27th, September 8th and
        // October 21st
        Date[] expectedHol2025 =
        [
            new(19, Month.February, 2025), // Chhatrapati Shivaji Maharaj Jayanti
            new(26, Month.February, 2025), // Mahashivratri
            new(14, Month.March, 2025), // Holi
            new(31, Month.March, 2025), // Ramzan Id
            new(1, Month.April, 2025), // Annual Bank Closing
            new(10, Month.April, 2025), // Mahavir Jayanti
            new(14, Month.April, 2025), // Ambedkar Jayanti
            new(18, Month.April, 2025), // Good Friday
            new(1, Month.May, 2025), // Maharashtra Day
            new(12, Month.May, 2025), // Buddha Pournima
            new(15, Month.August, 2025), // Independence Day
            new(27, Month.August, 2025), // Ganesh Chaturthi
            new(5, Month.September, 2025), // Id-E-Milad
            new(8, Month.September, 2025), // Id-E-Milad (moved)
            new(2, Month.October, 2025), // Gandhi Jayanti
            new(21, Month.October, 2025), // Diwali - Laxmi Pujan
            new(22, Month.October, 2025), // Diwali - Balipratipada
            new(5, Month.November, 2025), // Gurunank Jayanti
            new(25, Month.December, 2025), // Christmas
        ];
        Assert.Equal(
            expectedHol2025,
            c.HolidayList(new Date(1, Month.January, 2025), new Date(31, Month.December, 2025)));

        // QuantLib's master: holidays (1.44: business days)
        Assert.True(c.IsHoliday(new Date(18, Month.September, 2024)));
        Assert.True(c.IsHoliday(new Date(20, Month.November, 2024)));
    }
}
