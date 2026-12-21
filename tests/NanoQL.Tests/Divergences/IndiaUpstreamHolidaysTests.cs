// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// India's stock exchange clearing holidays of 2015 to 2018, 2021, 2022, 2024 and 2025. QuantLib 1.44's data start in
/// 2019 (<c>india.cpp:279</c>), lack nine of 2021's and 2022's (<c>:339</c>, <c>:369</c>), and lack six of 2024's and
/// 2025's, Id-E-Milad's moved days among them (<c>:418</c>, <c>:454</c>); QuantLib's master adds the last six (#3022,
/// <c>679ef90ed</c>), with twenty-eight new test lines, and the earlier years' (#3143, <c>2bcbddf31</c>), with two new
/// lists, which nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are
/// recorded beside them.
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

    [Fact]
    public void TheClearingHolidaysOf2015To2018()
    {
        // Upstream: QuantLib's master's lines for #3143 (calendars.cpp's testIndia), from the NSCCL circulars
        // NSE/CMPT/28438, NSE/CMPT/31421, NSCCL/CMPT/33820 and NSCCL/CMPT/36634; 1.44 has 22 of the 78, those its
        // rules give: Republic Day, Good Friday, Ambedkar Jayanti, Maharashtra Day, Independence Day, Gandhi Jayanti
        // and Christmas
        Calendar c = new India(IndiaMarket.NSE);
        Date[] expectedHol2015To2018 =
        [
            new(26, Month.January, 2015), // Republic Day
            new(17, Month.February, 2015), // Mahashivratri
            new(19, Month.February, 2015), // Chhatrapati Shivaji Maharaj Jayanti
            new(6, Month.March, 2015), // Holi
            new(1, Month.April, 2015), // Annual Bank Closing
            new(2, Month.April, 2015), // Mahavir Jayanti
            new(3, Month.April, 2015), // Good Friday
            new(14, Month.April, 2015), // Ambedkar Jayanti
            new(1, Month.May, 2015), // Maharashtra Day
            new(4, Month.May, 2015), // Buddha Pournima
            new(1, Month.July, 2015), // Annual Closing of RBI
            new(18, Month.August, 2015), // Parsi New Year
            new(17, Month.September, 2015), // Ganesh Chaturthi
            new(25, Month.September, 2015), // Bakri Id
            new(2, Month.October, 2015), // Gandhi Jayanti
            new(22, Month.October, 2015), // Dasera
            new(11, Month.November, 2015), // Diwali - Laxmi Pujan
            new(12, Month.November, 2015), // Diwali - Balipratipada
            new(25, Month.November, 2015), // Gurunank Jayanti
            new(24, Month.December, 2015), // Id-E-Milad
            new(25, Month.December, 2015), // Christmas

            new(26, Month.January, 2016), // Republic Day
            new(19, Month.February, 2016), // Chhatrapati Shivaji Maharaj Jayanti
            new(7, Month.March, 2016), // Mahashivratri
            new(24, Month.March, 2016), // Holi
            new(25, Month.March, 2016), // Good Friday
            new(1, Month.April, 2016), // Annual Bank Closing
            new(8, Month.April, 2016), // Gudi Padwa
            new(14, Month.April, 2016), // Ambedkar Jayanti
            new(15, Month.April, 2016), // Ram Navami
            new(19, Month.April, 2016), // Mahavir Jayanti
            new(6, Month.July, 2016), // Ramzan Id
            new(15, Month.August, 2016), // Independence Day
            new(17, Month.August, 2016), // Parsi New Year
            new(5, Month.September, 2016), // Ganesh Chaturthi
            new(13, Month.September, 2016), // Bakri Id
            new(11, Month.October, 2016), // Dasera
            new(12, Month.October, 2016), // Moharram
            new(31, Month.October, 2016), // Diwali - Balipratipada
            new(14, Month.November, 2016), // Gurunank Jayanti
            new(12, Month.December, 2016), // Id-E-Milad

            new(26, Month.January, 2017), // Republic Day
            new(24, Month.February, 2017), // Mahashivratri
            new(13, Month.March, 2017), // Holi
            new(28, Month.March, 2017), // Gudi Padwa
            new(4, Month.April, 2017), // Ram Navami
            new(14, Month.April, 2017), // Good Friday, Ambedkar Jayanti
            new(1, Month.May, 2017), // Maharashtra Day
            new(10, Month.May, 2017), // Buddha Pournima
            new(26, Month.June, 2017), // Ramzan Id
            new(15, Month.August, 2017), // Independence Day
            new(17, Month.August, 2017), // Parsi New Year
            new(25, Month.August, 2017), // Ganesh Chaturthi
            new(2, Month.October, 2017), // Gandhi Jayanti
            new(19, Month.October, 2017), // Diwali - Laxmi Pujan
            new(20, Month.October, 2017), // Diwali - Balipratipada
            new(1, Month.December, 2017), // Id-E-Milad
            new(25, Month.December, 2017), // Christmas

            new(26, Month.January, 2018), // Republic Day
            new(13, Month.February, 2018), // Mahashivratri
            new(19, Month.February, 2018), // Chhatrapati Shivaji Maharaj Jayanti
            new(2, Month.March, 2018), // Holi
            new(29, Month.March, 2018), // Mahavir Jayanti
            new(30, Month.March, 2018), // Good Friday
            new(30, Month.April, 2018), // Buddha Pournima
            new(1, Month.May, 2018), // Maharashtra Day
            new(15, Month.August, 2018), // Independence Day
            new(17, Month.August, 2018), // Parsi New Year
            new(22, Month.August, 2018), // Bakri Id
            new(13, Month.September, 2018), // Ganesh Chaturthi
            new(20, Month.September, 2018), // Moharram
            new(2, Month.October, 2018), // Gandhi Jayanti
            new(18, Month.October, 2018), // Dasera
            new(7, Month.November, 2018), // Diwali - Laxmi Pujan
            new(8, Month.November, 2018), // Diwali - Balipratipada
            new(21, Month.November, 2018), // Id-E-Milad
            new(23, Month.November, 2018), // Gurunank Jayanti
            new(25, Month.December, 2018), // Christmas
        ];
        Assert.Equal(
            expectedHol2015To2018,
            c.HolidayList(new Date(1, Month.January, 2015), new Date(31, Month.December, 2018)));
    }

    [Fact]
    public void TheClearingHolidaysOf2021And2022()
    {
        // Upstream: QuantLib's master's lines for #3143 (calendars.cpp's testIndia), from the NSE Clearing circulars
        // NCL/CMPT/46687 and NCL/CMPT/50630; 1.44 lacks April 1st, May 13th, August 16th and 19th and November 4th,
        // 2021, and April 1st, August 9th and 16th and October 24th, 2022
        Calendar c = new India(IndiaMarket.NSE);
        Date[] expectedHol2021To2022 =
        [
            new(26, Month.January, 2021), // Republic Day
            new(19, Month.February, 2021), // Chhatrapati Shivaji Maharaj Jayanti
            new(11, Month.March, 2021), // Mahashivratri
            new(29, Month.March, 2021), // Holi
            new(1, Month.April, 2021), // Annual Bank Closing
            new(2, Month.April, 2021), // Good Friday
            new(13, Month.April, 2021), // Gudi Padwa
            new(14, Month.April, 2021), // Ambedkar Jayanti
            new(21, Month.April, 2021), // Ram Navami
            new(13, Month.May, 2021), // Ramzan Id
            new(26, Month.May, 2021), // Buddha Pournima
            new(21, Month.July, 2021), // Bakri Id
            new(16, Month.August, 2021), // Parsi New Year
            new(19, Month.August, 2021), // Moharram
            new(10, Month.September, 2021), // Ganesh Chaturthi
            new(15, Month.October, 2021), // Dasera
            new(19, Month.October, 2021), // Id-E-Milad
            new(4, Month.November, 2021), // Diwali - Laxmi Pujan
            new(5, Month.November, 2021), // Diwali - Balipratipada
            new(19, Month.November, 2021), // Gurunank Jayanti

            new(26, Month.January, 2022), // Republic Day
            new(1, Month.March, 2022), // Mahashivratri
            new(18, Month.March, 2022), // Holi
            new(1, Month.April, 2022), // Annual Bank Closing
            new(14, Month.April, 2022), // Ambedkar Jayanti, Mahavir Jayanti
            new(15, Month.April, 2022), // Good Friday
            new(3, Month.May, 2022), // Ramzan Id
            new(16, Month.May, 2022), // Buddha Pournima
            new(9, Month.August, 2022), // Moharram
            new(15, Month.August, 2022), // Independence Day
            new(16, Month.August, 2022), // Parsi New Year
            new(31, Month.August, 2022), // Ganesh Chaturthi
            new(5, Month.October, 2022), // Dasera
            new(24, Month.October, 2022), // Diwali - Laxmi Pujan
            new(26, Month.October, 2022), // Diwali - Balipratipada
            new(8, Month.November, 2022), // Gurunank Jayanti
        ];
        Assert.Equal(
            expectedHol2021To2022,
            c.HolidayList(new Date(1, Month.January, 2021), new Date(31, Month.December, 2022)));
    }
}
