ENTRY(Hook_BattleScan_GetClientID)
/* The permanent hooks can execute while another overlay owns this RAM. */
NOCROSSREFS_TO(.ai_vm .text .rodata .data)
SECTIONS {
    /* Only code entered from the trainer VM belongs here. The original
       32-byte BSS remains at its old address as zero-filled image data. */
    .ai_vm 0x02181EE0 : {
        KEEP(*(.ai_vm))
        . = ALIGN(4);
    }
    ASSERT(. <= 0x021922C0, "AI VM overlaps overlay 29")
    . = 0x02236780;
    .text : {
        KEEP(*(.text.entry))
        KEEP(*(.text.ai_entry))
        *(.text*)
    }
    .rodata : ALIGN(4) {
        *(.rodata*)
    }
    .data : ALIGN(4) {
        *(.data*)
    }
    ASSERT(. <= 0x0223F180, "Layer 1 payload overflow into Redux-only ability slot")
    .bss 0x02236500 (NOLOAD) : {
        *(.bss*)
        *(COMMON)
    }
    ASSERT(. <= 0x02236780, "Payload .bss overflow into AL[7]")
    /DISCARD/ : {
        *(.ARM.attributes)
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}

/* Zero-byte direct AAPCS Thumb aliases (eliminates 8-28 B pass-through trampolines) */
Hook_BattleScan_InitSlot = c_hook_init_slot;
Hook_BattleScan_CheckCanSwitch = c_hook_check_can_switch;
Hook_BattleScan_FormatSwitchError = c_hook_format_switch_error;
Hook_Difficulty_GetLevelCap = c_hook_get_difficulty_level_cap;
Hook_EdgeEXP_ClampBattleExp = c_hook_clamp_battle_exp_edge;
Hook_EdgeEXP_ClampExpAtLevel = c_hook_clamp_exp_at_level_edge;
Hook_DexNav_ClampLevel = c_hook_dexnav_clamp_level;
Hook_Challenge_GetBattleStyle = c_hook_get_battle_style;
Hook_Challenge_NoBattleItems = c_hook_challenge_no_battle_items;
Hook_Collection_GetOptionFlags = c_hook_collection_get_option_flags;
Hook_OW_FieldTick_Gate = c_hook_ow_field_tick;
Hook_OW_GyoeInit = c_hook_ow_gyoe_init;
Hook_OW_GyoeDel = c_hook_ow_gyoe_del;
Hook_OW_GyoePos = c_hook_ow_gyoe_pos;
Hook_BattleInfo_GaugeUpdate = c_hook_battle_info_gauge_update;
Hook_BattleInfo_GaugeExit = c_hook_battle_info_gauge_exit;
Hook_BattleInfo_DrawMoveTiles = c_hook_battle_info_draw_move_tiles;
Hook_BattleInfo_StartTargetSelect = c_hook_battle_info_start_target_select;
Hook_BattleInfo_DrawTargetPanels = c_hook_battle_info_draw_target_panels;
Hook_QuickThrow_DrawRootHud = c_hook_quick_throw_draw_root_hud;
Hook_Season_GetRTC = c_hook_rtc_get_season;
Hook_FakeRTC_GetTime = c_hook_rtc_get_time;
Hook_FakeRTC_GetTimeSeconds = c_hook_rtc_get_time_seconds;
Hook_ActorSave_Save = c_hook_actor_save_save;
Hook_ActorSave_Load = c_hook_actor_save_load;
Hook_TrainerParty_Difficulty = c_hook_trainer_party_difficulty;
Hook_SaveControl_InitNewGame = c_hook_save_init_new_game;
Hook_SaveControl_Erase = c_hook_save_erase;
Hook_G3DActorSetAnimFrame_Zero = c_hook_g3d_set_anim_frame_zero;
Hook_FindScriptActor_Self = c_hook_find_script_actor_self;
Hook_EventSave_Update = c_hook_event_save_update;
Hook_Arc_TrackCreate = c_hook_arc_track_create;
Hook_Arc_TrackFree = c_hook_arc_track_free;
Hook_NCLR_ReadById = c_hook_nclr_read_by_id;
Hook_NCLR_ReadByArc = c_hook_nclr_read_by_arc;
Hook_NCLR_RecolorAndFlush = c_hook_nclr_recolor_and_flush;
Hook_ReadNCLR_ById = c_hook_g2dio_read_nclr_by_id;
Hook_ReadNCLR_Arc = c_hook_g2dio_read_nclr_arc;
Hook_Clact_LoadPlttData = c_hook_clact_load_pltt_data;
Hook_UiTheme_IsWhite2 = c_hook_ui_theme_is_white2;
Hook_UiTheme_GetGameVersion = c_hook_ui_theme_get_game_version;
Hook_Accent_IsPink = c_hook_accent_is_pink;
Hook_CGear_InitBaseGender = c_hook_cgear_init_base_gender;
Hook_MedalBox_GetRankPalette = c_hook_medal_box_get_rank_palette;
Hook_IntroG3d_NewScene = c_hook_intro_g3d_new_scene;
Hook_TC_InitRank = c_hook_tc_init_rank;
Hook_TC_LoadCardPalette = c_hook_tc_load_card_palette;
Hook_TC_LoadBackScreen = c_hook_tc_load_back_screen;
Hook_Dex_GetFormCount = c_hook_dex_get_form_count;
Hook_Dex_FormMsgId = c_hook_dex_form_msg_id;
Hook_Dex_RegisterForm = c_hook_dex_register_form;
Hook_Bag_MenuSort = c_hook_bag_menu_sort;
Hook_ConsumeItemToUsed = c_hook_consume_item_to_used;
Hook_BattleEnd_SetHeldItem = c_hook_battle_end_set_item;
Hook_CapSwap_OV12_AfterBattle = c_hook_capswap_ov12_after_battle;
Hook_CapSwap_OV166_AddMon = c_hook_capswap_ov166_add_mon;
Hook_CapSwap_OV297_YesNoTick = c_hook_capswap_ov297_yesno_tick;
Hook_CapSwap_OV165_IsEgg = c_hook_capswap_ov165_is_egg;
Hook_BattleBag_DrawQty = c_hook_battle_bag_draw_qty;
Hook_OW_WildEncounter_Gate = c_hook_ow_wild_encounter;
Hook_BattleInfo_PrintMoveName = c_hook_print_move_name;
Hook_Intro_InitSkin = c_hook_intro_init_skin;
Hook_Intro_PickSkin = c_hook_intro_pick_skin;
Hook_Skin_Remap32 = c_hook_skin_remap32;
Hook_Skin_Remap8_Read = c_hook_skin_remap8_read;
