if (count_up == 1)
{
    seconds += (1 / room_speed);
}
if (seconds < 60 && seconds > 59.9)
{
    seconds = 0;
    minutes++;
}
if (minutes == 60)
{
    minutes = 0;
    hours++;
}
