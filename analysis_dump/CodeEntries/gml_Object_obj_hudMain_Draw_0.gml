if (global.hudState == "normal")
{
    if (global.rings == 0)
    {
        image_speed = 0.1;
        draw_sprite(spr_hudmain, image_index, view_xview[0], view_yview[0]);
    }
    else
    {
        image_speed = 0;
        draw_sprite(spr_hudmain, 1, view_xview[0], view_yview[0]);
    }
}
else if (global.hudState == "hidden")
{
    draw_sprite(spr_hudHidden1, image_index, view_xview[0], view_yview[0]);
}
else if (global.hudState == "v5")
{
    if (global.hudV5Invert)
    {
        draw_sprite(spr_hudV5, 1, view_xview[0], view_yview[0]);
    }
    else
    {
        draw_sprite(spr_hudV5, 0, view_xview[0], view_yview[0]);
    }
}
