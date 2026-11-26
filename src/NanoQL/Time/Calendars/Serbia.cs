// SPDX-FileCopyrightText: Copyright (C) 2026 SoftSolution srl
// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0 AND BSD-3-Clause
// Upstream: ql/time/calendars/serbia.hpp ql/time/calendars/serbia.cpp @ v1.44
// Ported to C# from QuantLib and modified by the nanoql Authors.

namespace NanoQL.Time;

/// <summary>The Serbian calendars.</summary>
/// <remarks>
/// <para>
/// Holidays for the Belgrade stock exchange (see https://www.belex.rs/eng/trzista_i_hartije/kalendar):
/// <list type="bullet">
/// <item><description>Saturdays</description></item>
/// <item><description>Sundays</description></item>
/// <item><description>New Year, January 1st</description></item>
/// <item><description>New Year, January 2nd</description></item>
/// <item><description>Serbian Orthodox Christmas, January 7th</description></item>
/// <item><description>Serbian Statehood Day, February 15 &amp; 16th</description></item>
/// <item><description>Orthodox Good Friday</description></item>
/// <item><description>Orthodox Easter Monday</description></item>
/// <item><description>Labour Day, May 1st and 2nd</description></item>
/// <item><description>Armistice Day in World War I, Novemeber 11th</description></item>
/// <item><description>the first working day after one of the days of New Year, Statehood Day, Labour Day or Armistice
/// Day falling on a Sunday</description></item>
/// <item><description>Trading system maintenance, statistics and data migration, December 31st</description></item>
/// </list>
/// </para>
/// <para>
/// Good Friday and Easter Monday follow Orthodox Easter, as the exchange's calendar and QuantLib's master since 1.44
/// (#3051) have them; QuantLib 1.44 takes Western Easter's: a documented divergence. Labour Day's second day and the
/// working day after a holiday on a Sunday are QuantLib's master's (#3051) too, in place of 1.44's February 17th rule,
/// which made it a holiday only when both days of Statehood Day fell on a weekend.
/// </para>
/// </remarks>
public sealed class Serbia : Calendar
{
    // all calendar instances share the same implementation instance
    private static readonly Impl BseImplInstance = new BseImpl();

    private readonly Impl impl;

    /// <summary>Initializes a new instance of the <see cref="Serbia"/> class for the given market.</summary>
    /// <param name="market">The market whose holidays the calendar follows.</param>
    /// <exception cref="ArgumentOutOfRangeException">The market isn't a member of the enum.</exception>
    public Serbia(SerbiaMarket market = SerbiaMarket.BSE)
    {
        switch (market)
        {
            case SerbiaMarket.BSE:
                impl = BseImplInstance;
                break;
            default:
                throw new ArgumentOutOfRangeException(nameof(market), market, "unknown market");
        }

        ApplyEdits(ConventionProvider.ReadCalendarEdits($"Serbia.{market}"));
    }

    /// <inheritdoc/>
    public override string Name => impl.Name;

    /// <inheritdoc/>
    public override bool IsWeekend(Weekday w) => impl.IsWeekend(w);

    /// <inheritdoc/>
    protected override bool IsBusinessDayCore(Date date) => impl.IsBusinessDay(date);

    // The market-specific rules; QuantLib's Calendar::Impl.
    private abstract class Impl
    {
        public abstract string Name { get; }

        public abstract bool IsWeekend(Weekday w);

        public abstract bool IsBusinessDay(Date date);
    }

    // Western weekend, Orthodox Easter: the Belgrade Stock Exchange closes on Orthodox Good Friday and Easter Monday,
    // where QuantLib's implementation derives from WesternImpl and takes Western Easter's
    private sealed class BseImpl : Impl
    {
        public override string Name => "Belgrade stock exchange";

        public override bool IsWeekend(Weekday w) => WesternImpl.IsWeekend(w);

        public override bool IsBusinessDay(Date date)
        {
            Weekday w = date.Weekday;
            int d = date.DayOfMonth, dd = date.DayOfYear;
            Month m = date.Month;
            int y = date.Year;
            int em = OrthodoxImpl.EasterMonday(y);
            // Serbian holidays
            if (WesternImpl.IsWeekend(w)
                // New Year
                || (d == 1 && m == Month.January)
                || (d == 2 && m == Month.January)
                // Serbian Orthodox Christmas
                || (d == 7 && m == Month.January)
                // Serbian Statehood Day
                || (d == 15 && m == Month.February)
                || (d == 16 && m == Month.February)
                // Orthodox Good Friday
                || (dd == em - 3 && y >= 2016)
                // Orthodox Easter Monday
                || (dd == em)
                // Labour Day
                || (d == 1 && m == Month.May)
                || (d == 2 && m == Month.May)
                // Armistice Day in World War I
                || (d == 11 && m == Month.November)
                // When one of the days of New Year, Statehood Day, Labour Day or
                // Armistice Day falls on a Sunday, the first following working
                // day is a holiday (this does not apply to Christmas and Easter)
                || (d == 3 && m == Month.January && (w == Weekday.Monday || w == Weekday.Tuesday))
                || (d == 17 && m == Month.February && (w == Weekday.Monday || w == Weekday.Tuesday))
                || (d == 3 && m == Month.May && (w == Weekday.Monday || w == Weekday.Tuesday))
                // May 2nd on Easter Sunday: May 3rd is Easter Monday, so the moved holiday is May 4th
                || (d == 4 && m == Month.May && dd == em + 1)
                || (d == 12 && m == Month.November && w == Weekday.Monday)
                // Trading system maintenance, statistics and data migration
                || (d == 31 && m == Month.December))
            {
                return false;
            }

            return true;
        }
    }
}
