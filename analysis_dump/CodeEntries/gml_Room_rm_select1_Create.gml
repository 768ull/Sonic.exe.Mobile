if (os_type == os_android)
{
    instance_create(view_xview[0], view_yview[0], obj_touchControl);
}
instance_create(view_xview[0], view_yview[0], obj_fadeIn);
audio_play_music(2, 1);
