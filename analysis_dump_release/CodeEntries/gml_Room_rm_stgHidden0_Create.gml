audio_play_music(11, 1);
global.tailsHiddenClear = 1;
instance_create(view_xview[0], view_yview[0], obj_staticTrans);
if (os_type == os_android)
{
    instance_create(view_xview[0], view_yview[0], obj_touchControl);
}
instance_create(view_xview[0], view_yview[0], obj_fadeIn);
obj_hudMain.image_speed = 0.25;
global.character = "tails";
