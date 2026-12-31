action_font(1, 1);
action_color(16777215);
if (os_type == os_windows)
{
    draw_text(2023, 172, "You're fun to play with, " + environment_get_variable("USERNAME") + ".");
}
else
{
    draw_text(2023, 172, "You're fun to play with, kid.");
}
draw_text(3989, 83, "But this is my world...");
draw_text(6188, 71, "Won't be long now...");
if (os_type == os_windows)
{
    draw_text(9000, 341, "Soon, " + environment_get_variable("USERNAME") + " will be joining us...");
    draw_text(13288, 156, environment_get_variable("USERNAME") + ", are you listening?");
}
else
{
    draw_text(9000, 341, "Soon, you will be joining us...");
    draw_text(13288, 156, "Hey, are you listening?");
}
