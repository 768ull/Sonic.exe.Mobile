with (obj_torch)
{
    action_sprite_set(68, 0, 0.15);
}
audio_stop_music();
action_end_sound(8);
action_sound(25, 0);
action_create_object(obj_fadeIn, view_xview[0], view_yview[0]);
background_index[0] = bg_robotnik3;
