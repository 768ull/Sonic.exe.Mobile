if (global.tailsHiddenClear == 1)
{
    instance_create(272, 246, obj_negaRing);
}
if (os_type == os_android)
{
    instance_create(view_xview[0], view_yview[0], obj_touchControl);
}
obj_hillWater.sprite_index = spr_hillWater;
obj_hillWater.image_speed = 0.2;
view_xview[0] = 480;
instance_create(view_xview[0], view_yview[0], obj_hudMain);
instance_create(view_xview[0], view_yview[0], obj_score_controller);
instance_create(view_xview[0], view_yview[0], obj_rings_controller);
instance_create(view_xview[0], view_yview[0], obj_countup_controller);
instance_create(view_xview[0] + 13, view_yview[0] + 406, obj_hudIcon);
instance_create(view_xview[0], view_yview[0], obj_fadeIn);
instance_create(700, 300, obj_sonicTree);
