// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// The US government bond market's closure of September 12th, 2001, after the September 11 attacks. QuantLib 1.44's
/// special closings for the market hold three later days and not this one (<c>unitedstates.cpp:319-326</c>);
/// QuantLib's master adds it (#3034, <c>6042ed01b</c>), with seven new test lines, which nanoql takes ahead of the pin,
/// as a fix. The lines below are upstream's; QuantLib 1.44's answer is recorded beside them.
/// </summary>
public class UnitedStatesUpstreamHolidaysTests
{
    [Fact]
    public void TheGovernmentBondMarketClosedOnSeptember12th2001()
    {
        // Upstream: QuantLib's master's lines for #3034 (calendars.cpp's testUSGovernmentBondMarket)
        Calendar c = new UnitedStates(UnitedStatesMarket.GovernmentBond);

        // QuantLib's master: Labor Day and September 12th (1.44: Labor Day alone)
        Date[] expectedHol =
        [
            new(3, Month.September, 2001), // Labor Day
            new(12, Month.September, 2001), // Closure following the September 11 attacks
        ];
        Assert.Equal(
            expectedHol,
            c.HolidayList(new Date(1, Month.September, 2001), new Date(30, Month.September, 2001)));
    }
}
