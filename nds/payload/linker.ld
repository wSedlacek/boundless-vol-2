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
    . = 0x02236980;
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
    ASSERT(. <= 0x0223F580, "Layer 1 payload overflow into Vol. II-only ability slot")
    .bss 0x02236660 (NOLOAD) : {
        *(.bss*)
        *(COMMON)
    }
    ASSERT(. <= 0x02236980, "Payload .bss overflow into AL[7]")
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
Hook_Def3DBg_LoadTable = c_hook_def_3d_bg_arc_load;
Hook_OW_FieldTick_Gate = c_hook_ow_field_tick;
Hook_OW_MapLoad = c_hook_ow_map_load;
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

/* Direct Thumb BL symbols for hot OV167 / ARM9 battle helpers (all within +/-4 MB) */
B2_PML_MoveGetParam_FN       = 0x02021281;
B2_PML_MoveGetType_FN        = 0x02021721;
B2_PML_MoveGetBasePower_FN   = 0x02021731;
B2_PML_MoveIsDamaging_FN     = 0x0202186D;
B2_GetSideFromMonID_FN       = 0x0219D31D;
B2_ServerEvent_GetWeather_FN = 0x021A6561;
B2_CalculateSpeed_FN         = 0x021ABD09;
B2_CheckSideCondition_FN     = 0x021ABE05;
B2_GetMonID_FN               = 0x021BAC41;
B2_GetBattleMonMoveCount_FN  = 0x021BAC49;
B2_MoveGetID_FN              = 0x021BACC1;
B2_GetMovePP_FN              = 0x021BAD85;
B2_GetPokeType_FN            = 0x021BAFFD;
B2_DoesMonHaveType_FN        = 0x021BB015;
B2_GetBattleMonStat_FN       = 0x021BB1B5;
B2_GetBattleMonHeldItem_FN   = 0x021BB341;
B2_GetBattleMonStatus_FN     = 0x021BBAA9;
B2_CheckCondition_FN         = 0x021BBAC5;
B2_GetPokeParam_FN           = 0x0219D211;
B2_GetBattleMonFromParty_FN  = 0x0219D4F5;
B2_GetBattleMon_FN           = 0x021AB835;
B2_GetMonPos_FN              = 0x021AB841;
B2_ExpandOpponents_FN        = 0x021ABAA9;
B2_IsActive_FN               = 0x021ABC8D;
B2_CanUseItem_FN             = 0x021ABD8D;
B2_GetSideConditionCount_FN  = 0x021ABE11;
B2_CanPokemonBattle_FN       = 0x021BB37D;
B2_PokeTypePair_GetType1_FN  = 0x021CE53D;
B2_PokeTypePair_GetType2_FN  = 0x021CE545;
B2_PokeTypePair_IsMonotype_FN = 0x021CE5E9;
B2_PML_MoveGetFlag_FN        = 0x02021411;
B2_PML_ItemIsBerry_FN        = 0x02026BF5;
B2_Server_GetServerFlow_FN   = 0x0219F38D;
B2_MovePriority_FN           = 0x021A0381;
B2_ServerEvent_GetMoveParam_FN = 0x021A9FCD;
B2_GetMoveTypeEff_FN         = 0x021AB8ED;
B2_OutOfRange_FN             = 0x021ABDD1;
B2_BtlClient_GetParty_FN     = 0x021B9181;
B2_GetTurnsOnField_FN        = 0x021BB3A5;
B2_GetAdditionalConditionFlag_FN = 0x021BB3DD;
B2_GetHPRatio_FN             = 0x021BB445;
B2_GetPreviousMoveUsed_FN    = 0x021BBFB9;
B2_IsIllusionEnabled_FN      = 0x021BC425;
B2_AL4_GetTerrain_FN         = 0x02211245;
B2_ServerEvent_CalcDamage_FN = 0x0221FD11;
B2_BtlSetup_GetBattleStyle_FN = 0x0219BD81;
B2_MainMod_GetActiveSlots_FN = 0x0219C3E5;
B2_GetIllusionDisguise_FN    = 0x0219CC59;
B2_IsAllyMonID_FN            = 0x0219D301;
B2_AL4_CheckDisguiseIceFace_FN = 0x0221E9BD;
B2_MonParty_FN               = 0x021ABB0D;
B2_PartySize_FN              = 0x0219D489;
B2_Turn_FN                   = 0x021ABC79;
B2_GetTurnHistory_FN         = 0x021ABC71;
B2_GetBattleTerrain_FN       = 0x021ABCB5;
B2_CheckIfMonToSwitchToWithSE_FN = 0x021B5799;
B2_IsFainted_FN              = 0x021BB369;
B2_GetTurnFlag_FN            = 0x021BB3B1;
B2_GetTypeEffectiveness_FN   = 0x021BD161;
B2_fixed_round_FN            = 0x021BD325;
B2_BattleRandRange_FN        = 0x021BD3A1;
B2_ItemGetParam_FN           = 0x021BD885;
B2_TurnHistory_GetFaintCount_FN = 0x021CCB15;
B2_TurnHistory_GetFaintedMonID_FN = 0x021CCB25;
B2_IsItemUnremovable_FN      = 0x021CDF29;
B2_MoveEvent_AddItem_FN      = 0x021C5B05;
B2_MoveEvent_RemoveItem_FN   = 0x021C5BBD;
B2_GetTypeEffectivenessMult_FN = 0x021BD1FD;
B2_OV167_ViewCore_GetMon_FN  = 0x021CEEC1;
B2_GFL_BitmapFillArea_FN     = 0x020470F9;
B2_PaletteFade_WriteData_FN  = 0x02026E65;
B2_OV168_GetPaletteFade_FN   = 0x021E00B9;
B2_OV168_GetBattleType_FN    = 0x021E00F9;
B2_PokePara_GetParam_BI_FN   = 0x0201CCF9;
B2_PokePara_IsShiny_BI_FN    = 0x0201CDAD;
B2_TextRendererDrawToBitmap_FN = 0x02021CFD;
B2_FontGetBlockWidth_FN      = 0x02022889;
B2_PaletteFade_LoadFromVRAM_FN = 0x02026F7D;
B2_CLACT_AllocChars_FN       = 0x0204B8BD;
B2_CLACT_FreeChars_FN        = 0x0204B98D;
B2_CLACT_WriteCharData_FN    = 0x0204BAB9;
B2_CLACT_LoadPlttRange_FN    = 0x0204BBB9;
B2_CLACT_FreePltt_FN         = 0x0204BCD1;
B2_CLACT_ReplacePlttData_FN  = 0x0204BD11;
B2_CLACT_GetPlttVramAddr_FN  = 0x0204BDC1;
B2_CLACT_LoadCellAnims_FN    = 0x0204BDE1;
B2_CLACT_FreeCellAnims_FN    = 0x0204BE65;

/* Direct Thumb BL symbols for hot OV12 / OV36 / ARM9 overworld helpers */
B2_GFL_HeapAlloc_FN          = 0x0203A1FD;
B2_G3D_ResLoad_FN            = 0x02049385;
B2_G3D_ResFree_FN            = 0x02049405;
B2_G3D_ResSetup_FN           = 0x020494AD;
B2_G3D_MdlCreate_FN          = 0x0204972D;
B2_G3D_MdlFree_FN            = 0x020497D5;
B2_G3D_MdlGetData_FN         = 0x02049809;
B2_G3D_ObjCreate_FN          = 0x020498B9;
B2_G3D_ObjFree_FN            = 0x02049935;
B2_G3D_SetMaterialAlpha_FN   = 0x02068435;
B2_FLDEFF_GetArc_FN          = 0x021A3731;
B2_GYOE_LoadVanillaModels_FN = 0x021B3EA9;
B2_GYOE_DelOrig_FN           = 0x021B3E95;
B2_GYOE_CalcPosOrig_FN       = 0x021B41F5;
B2_Player_GetMMDL_FN         = 0x0219A6A1;
B2_MMDLSYS_SearchGridPos_FN  = 0x021A278D;
B2_Map_GetAttr_FN            = 0x021A29D1;
B2_MapAttr_GetBehavior_FN    = 0x021A1B15;
B2_FLDEFF_CheckRegist_FN     = 0x021A3799;
B2_FLDEFF_TaskDelete_FN      = 0x021A3A71;
B2_FLDEFF_GyoeCreateAuto_FN  = 0x021B3F65;
B2_Field_GetEncountZone_FN   = 0x0215E8C9;
B2_MMDL_CanSetAcmd_FN        = 0x02166E45;
B2_MMDL_SetAcmd_FN           = 0x02166E89;
B2_MMDL_SetWPosAll_FN        = 0x02167BCD;
B2_Acmd_WalkCode_FN          = 0x0218EFBD;
B2_PML_PersonalGetParam_FN   = 0x0201EF1D;
B2_GameData_GetSaveData_FN   = 0x02017935;
B2_SaveData_GetEncountSave_FN = 0x0200DCF1;
B2_OV36_EncCtx_Init_FN       = 0x021A0A1D;
OW_GameData_GetParty_FN      = 0x0201735D;
/* Thumb entry points within the relocated overworld AL6 blob. */
BB2_OW_AL6                   = 0x0223F980;
__aeabi_idiv                 = 0x02073F65; /* FX_DivS32 (hardware divider) */
BB2_OW_FIELD_TICK_SYM        = BB2_OW_AL6 + 0x05D;
BB2_OW_DESPAWN_SLOT_SYM      = BB2_OW_AL6 + 0x805;
BB2_OW_WILD_ENCOUNTER_SYM    = BB2_OW_AL6 + 0x991;
BB2_OW_GET_SLOT_ACTOR_SYM    = BB2_OW_AL6 + 0x821;
BB2_OW_MAP_CTX_INIT_SYM      = BB2_OW_AL6 + 0xC3D;
BB2_OW_SPACING_SYM           = BB2_OW_AL6 + 0xC91;
BB2_OW_SPAWN_SLOT_SYM        = BB2_OW_AL6 + 0x861;
B2_OV12_EvScriptCall_FN      = 0x0215366D;
B2_OV33_FieldEvCheckArea_FN  = 0x02176EC5;
B2_ActorSave_Init_FN         = 0x0200FB5D;
B2_ActorSave_IterSave_FN     = 0x0200FDD9;
B2_ActorSave_SaveOne_FN      = 0x0200FBE5;
B2_ActorSave_IterLoad_FN     = 0x0200FE11;
B2_ActorSave_LoadOne_FN      = 0x0200FC85;
B2_OW_GameSys_GetData_FN     = 0x02016AD9;
B2_OW_PokePara_GetParam_FN   = 0x0201CCF9;
B2_OW_PokePara_Decrypt_FN    = 0x0201CC0D;
B2_OW_PokePara_Encrypt_FN    = 0x0201CC4D;
B2_EncounterSystem_Create_FN = 0x021A1641;
B2_Field_GetPlayerStateZoneID_FN = 0x021804D9;
B2_IsPosOccupiedByActor_FN   = 0x021A278D;
B2_OW_PokeParty_FirstReady_FN = 0x0201FEE9;
B2_OW_PokeParty_GetPkm_FN    = 0x0201FF09;
B2_OW_EventWork_GetPtr_FN    = 0x02019295;
B2_OW_HID_Pressed_FN         = 0x0203DEFD;
B2_OW_Field_CanMenu_FN       = 0x02027ACD;
B2_OW_RTC_GetDate_FN         = 0x0204424D;
B2_OW_SaveData_GetConfig_FN  = 0x02008DDD;
BB2_OW_ORIG_FIELD_TICK_SYM   = 0x01FFFE5D;
B2_OW_RepelInactive_SYM      = 0x01FFFEED;

/* Direct Thumb BL symbols for capture_swap.c ARM9 helpers */
CS_GFL_HeapAllocMemory       = 0x0203A1FD;
CS_GFL_HeapFreeMemory        = 0x0203A24D;
CS_GMEVENT_Create            = 0x02016CB5;
CS_GMEVENT_GetWork           = 0x02016EDD;
CS_GMEVENT_CallEvent         = 0x02016D69;
CS_GMEVENT_CallSubProc       = 0x02016E39;
CS_EventCall_PokeList        = 0x020197D9;
CS_PokeList_AllocParam       = 0x02034C55;
CS_GameData_GetParty         = 0x0201735D;
CS_GameData_GetBoxData       = 0x02017365;
CS_GameData_GetSeason        = 0x020173AD;
CS_GameData_GetZukanSave     = 0x0200D191;
CS_ZukanSave_GetFlag         = 0x0200D1AD;
CS_PokeParty_GetPkmCount     = 0x0201FDF9;
CS_PokeParty_Add             = 0x0201FD6D;
CS_PokeParty_GetMemberPointer = 0x0201FF09;
CS_PokeParty_SetMember       = 0x0201FF15;
CS_PokeParty_SetSlotFlag     = 0x0202015D;
CS_PokemonParam_GetPPP       = 0x0201D621;
CS_CheckEvolveSpecies        = 0x02020789;
CS_BoxData_GetCurrentTray    = 0x0200795D;
CS_BoxData_SearchEmptySlot   = 0x02007995;
CS_BoxData_PutPokemon        = 0x02007795;
CS_GFL_MsgDataCreate         = 0x0204875D;
CS_GFL_MsgDataLoadStrbufNew  = 0x0204898D;
CS_GFL_MsgDataDelete         = 0x020487D5;
CS_GFL_StrBufFree            = 0x02048565;
CS_WordSet_RegisterPokeNick  = 0x02024465;
CS_WordSet_RegisterBoxName   = 0x0202470D;
CS_GFL_WordSetFormatStrbuf   = 0x02024921;
CS_GFL_UI_CheckTouchOrKey    = 0x0203D555;
CS_GFL_SoundBGMGetID         = 0x0200592D;
CS_GFL_SoundBGMPlay          = 0x02005DF5;
CS_GFL_SoundBGMFadeOut       = 0x02005EA1;
CS_GFL_SoundBGMIsPlaying     = 0x02005FA9;
CS_OV297_SubTick_Orig        = 0x021F4D29;
CS_OV168_BtlYesNo_Setup      = 0x021EAA3D;
CS_OV168_BtlYesNo_Tick       = 0x021EA4F5;
CS_OV165_IsEgg_Orig          = 0x0219F4B9;
