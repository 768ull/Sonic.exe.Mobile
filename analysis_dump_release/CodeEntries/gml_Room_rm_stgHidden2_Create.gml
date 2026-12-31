if (os_type == os_android)
{
    instance_create(view_xview[0], view_yview[0], obj_touchControl);
}
global.robotnikHiddenClear = 1;
audio_play_music(13, 1);
instance_create(view_xview[0], view_yview[0], obj_hudMain);
instance_create(view_xview[0], view_yview[0], obj_score_controller);
instance_create(view_xview[0], view_yview[0], obj_rings_controller);
instance_create(view_xview[0], view_yview[0], obj_countup_controller);
instance_create(view_xview[0] + 13, view_yview[0] + 406, obj_hudIcon);
instance_create(view_xview[0], view_yview[0], obj_fadeIn);
global.character = "robotnik";
