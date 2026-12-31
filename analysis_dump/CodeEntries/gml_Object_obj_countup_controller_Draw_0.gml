draw_set_font(fnt_1);
draw_set_halign(fa_left);
draw_set_color(c_black);
if (seconds < 10 && minutes < 10)
{
    draw_text(view_xview[0] + 127, view_yview[0] + 62, string(minutes) + ":0" + string(seconds));
}
else if (seconds >= 10 && minutes >= 10)
{
    draw_text(view_xview[0] + 127, view_yview[0] + 62, string(minutes) + ":" + string(seconds));
}
else if (seconds < 10 && minutes >= 10)
{
    draw_text(view_xview[0] + 127, view_yview[0] + 62, string(minutes) + ":0" + string(seconds));
}
else if (seconds >= 10 && minutes < 10)
{
    draw_text(view_xview[0] + 127, view_yview[0] + 62, string(minutes) + ":" + string(seconds));
}
draw_set_font(fnt_1);
draw_set_halign(fa_left);
draw_set_color(c_ltgray);
if (seconds < 10 && minutes < 10)
{
    draw_text(view_xview[0] + 128, view_yview[0] + 63, string(minutes) + ":0" + string(seconds));
}
else if (seconds >= 10 && minutes >= 10)
{
    draw_text(view_xview[0] + 128, view_yview[0] + 63, string(minutes) + ":" + string(seconds));
}
else if (seconds < 10 && minutes >= 10)
{
    draw_text(view_xview[0] + 128, view_yview[0] + 63, string(minutes) + ":0" + string(seconds));
}
else if (seconds >= 10 && minutes < 10)
{
    draw_text(view_xview[0] + 128, view_yview[0] + 63, string(minutes) + ":" + string(seconds));
}
