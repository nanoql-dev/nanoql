// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Sydney's bank holidays around ANZAC Day, and its APEC holiday of 2007, in Australia's settlement calendar. QuantLib
/// 1.44 has April 25th alone, whichever weekday it falls on (<c>australia.cpp:58-59</c>); QuantLib's master adds the
/// Monday after a Sunday April 25th up to 2010, Tuesday April 26th, 2011, after an Easter Monday on the 25th, the
/// additional holidays of April 27th, 2026, and April 26th, 2027, and September 7th, 2007 (#3133, <c>506c7b5bd</c>),
/// which nanoql takes ahead of the pin, as a fix. Upstream's change has no test lines, so the dates below are nanoql's,
/// from its rules; QuantLib 1.44's answers are recorded beside them. The exchange's calendar has none of the days, in
/// either.
/// </summary>
public class AustraliaUpstreamHolidaysTests
{
    [Fact]
    public void TheSettlementHolidaysAroundAnzacDayAndTheApecHoliday()
    {
        var settlement = new Australia(AustraliaMarket.Settlement);
        var exchange = new Australia(AustraliaMarket.ASX);

        // QuantLib's master: holidays (1.44: business days)
        Date[] added =
        [
            new(26, Month.April, 1909), new(26, Month.April, 1993), new(26, Month.April, 2004),
            new(26, Month.April, 2010), // the Monday after a Sunday April 25th
            new(26, Month.April, 2011), // Easter Monday moved to Tuesday
            new(27, Month.April, 2026), // the additional holidays, April 25th on a Saturday and on a Sunday
            new(26, Month.April, 2027),
            new(7, Month.September, 2007), // APEC
        ];
        foreach (Date date in added)
        {
            Assert.True(settlement.IsHoliday(date), $"{date}");
            Assert.True(exchange.IsBusinessDay(date), $"{date}");
        }

        // business days in both: no Monday after a Sunday April 25th from 2011, nor after a Saturday one
        Assert.True(settlement.IsBusinessDay(new Date(26, Month.April, 2021)));
        Assert.True(settlement.IsBusinessDay(new Date(27, Month.April, 2015)));
        Assert.True(settlement.IsBusinessDay(new Date(27, Month.April, 2009)));
    }
}
