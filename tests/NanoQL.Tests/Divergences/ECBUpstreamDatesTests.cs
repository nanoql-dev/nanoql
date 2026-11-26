// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// The ECB's reserve maintenance dates of 2025 to 2028. QuantLib 1.44's known dates end on December 18th, 2024, and it
/// refuses every later one (<c>ecb.cpp:147-155</c>); QuantLib's master adds the dates to December 13th, 2028 (#3032,
/// <c>86b3d4b51</c>), with a new test case, which nanoql takes ahead of the pin, as a fix. The lines below are
/// upstream's; QuantLib 1.44 refuses each with "ECB dates after December 18th, 2024 are unknown".
/// </summary>
public class ECBUpstreamDatesTests
{
    [Fact]
    public void EcbDatesFrom2025()
    {
        // Upstream: QuantLib's master's ecbDatesFrom2025 (dates.cpp), for #3032
        // starts of the reserve maintenance periods in the ECB indicative calendars
        Date[] expected =
        [
            new(5, Month.February, 2025), new(12, Month.March, 2025), new(23, Month.April, 2025),
            new(11, Month.June, 2025), new(30, Month.July, 2025), new(17, Month.September, 2025),
            new(5, Month.November, 2025), new(23, Month.December, 2025),
            new(11, Month.February, 2026), new(25, Month.March, 2026), new(6, Month.May, 2026),
            new(17, Month.June, 2026), new(29, Month.July, 2026), new(16, Month.September, 2026),
            new(4, Month.November, 2026), new(23, Month.December, 2026),
            new(10, Month.February, 2027), new(24, Month.March, 2027), new(6, Month.May, 2027),
            new(16, Month.June, 2027), new(28, Month.July, 2027), new(15, Month.September, 2027),
            new(3, Month.November, 2027), new(22, Month.December, 2027),
            new(9, Month.February, 2028), new(29, Month.March, 2028), new(10, Month.May, 2028),
            new(14, Month.June, 2028), new(26, Month.July, 2028), new(13, Month.September, 2028),
            new(18, Month.October, 2028), new(13, Month.December, 2028),
        ];

        var context = new EvaluationContext { EvaluationDate = new Date(18, Month.December, 2024) };
        var previousEcbDate = new Date(18, Month.December, 2024);
        foreach (Date expectedDate in expected)
        {
            Date nextEcbDate = ECB.Default.NextDate(context, previousEcbDate);
            Assert.True(
                nextEcbDate == expectedDate,
                $"next ECB date following {previousEcbDate} is {nextEcbDate} instead of {expectedDate}");
            previousEcbDate = expectedDate;
        }
    }
}
