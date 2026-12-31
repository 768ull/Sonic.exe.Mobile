obj_knuxSpriteMask.image_blend = c_red;
obj_knuxJumpMask.image_blend = c_red;
if (background_yscale[0] < 8)
{
    background_xscale[0] += 0.3;
    background_yscale[0] += 0.2;
}
else
{
    background_xscale[0] = 1;
    background_yscale[0] = 1;
}
