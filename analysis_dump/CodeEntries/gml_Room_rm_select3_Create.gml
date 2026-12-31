if (os_type == os_android)
{
    instance_create(view_xview[0], view_yview[0], obj_touchControl);
}
obj_select1.sprite_index = spr_select3;
instance_create(view_xview[0], view_yview[0], obj_fadeIn);
audio_play_music(2, 1);
