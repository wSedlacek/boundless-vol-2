INCLUDE nds/include/bw2_thumb.ld
ENTRY(Hook_BattleScan_GetClientID)
/* The permanent hooks can execute while another overlay owns this RAM. */
NOCROSSREFS_TO(.ai_vm .text .rodata .data)
SECTIONS {
    /* Only code that needs an AI client belongs here: OV170 loads with the
       battle view, except in WiFi battles. The original 32-byte BSS remains
       at its old address as zero-filled image data. */
    .ai_vm 0x02181EE0 : {
        KEEP(*(.ai_vm))
        *(.ai_vm_rodata)
        . = ALIGN(4);
    }
    ASSERT(. <= 0x021922C0, "AI VM overlaps overlay 29")
    . = 0x02236C80;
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
    ASSERT(. <= 0x0223F880, "Layer 1 payload overflow into Vol. II-only ability slot")
    .bss 0x02236960 (NOLOAD) : {
        *(.bss*)
        *(COMMON)
    }
    ASSERT(. <= 0x02236C80, "Payload .bss overflow into AL[7]")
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
Hook_MemoryLink_GetPlayerGender = c_hook_memory_link_get_gender;
Hook_MemoryLink_GetPlayerName = c_hook_memory_link_get_name;
Hook_StartMenu_NewGame = c_hook_start_menu_new_game;
Hook_NewGame_ApplyDifficulty = c_hook_new_game_apply_difficulty;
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
Hook_BattleEnd_BurmyTerrain = c_hook_battle_end_burmy_terrain;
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
Hook_HM_FindPartyUser = c_hook_hm_find_party_user;
Hook_HM_ScriptPartyHasMoveAny = c_hook_hm_script_party_has_move_any;
Hook_HM_TownMapFly = c_hook_hm_townmap_fly;
Hook_HM_PartyMenuSetItems = c_hook_hm_party_menu_set_items;
Hook_HM_PartyGetHMResult = c_hook_hm_party_get_hm_result;
Hook_HM_PartyDoMenuItem = c_hook_hm_party_do_menu_item;
Hook_HM_SummarySkillKeys = c_hook_hm_summary_skill_keys;
Hook_ScriptCmd_TrainerFlagGet = c_hook_script_trainer_flag_get;
Hook_BattleClient_ScChangeForm = c_hook_battle_sc_change_form;

/* Direct Thumb BL symbols for hot OV167 / ARM9 battle helpers (all within +/-4 MB) */
B2_PML_MoveGetParam_FN       = 0x02021281;
B2_PML_MoveGetType_FN        = 0x02021721;
B2_PML_MoveGetBasePower_FN   = 0x02021731;
B2_PML_MoveIsDamaging_FN     = 0x0202186D;
B2_GetSideFromMonID_FN       = 0x0219D31D;
B2_ServerEvent_GetWeather_FN = 0x021A6561;
B2_GetFieldEffectData_FN     = 0x0219BF61;
B2_ServerControl_AfterSwitchIn_FN = 0x021A14A9;
B2_BattleServerCommandQueue_PutMessage_FN = 0x021B15D1;
GymPush = 0x021AC3E5;
GymPop = 0x021AC409;
gym_rewrite = 0x021BCED1;
gym_floating = 0x021ABD75;
B2_BattleEvent_CallHandlers_FN = 0x021BC901;
B2_BattleEventVar_MulValue_FN = 0x021BCF19;
B2_BattleEventVar_GetValue_FN = 0x021BCF71;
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
B2_PokePara_GetParam_BI_FN   = B2_PokePara_GetParam;
B2_PokePara_IsShiny_BI_FN    = B2_PokePara_IsShiny;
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
B2_GFL_HeapAlloc_FN          = B2_GFL_HeapAllocate;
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
BB2_OW_AL6                   = 0x0223FC80;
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
B2_OW_GameSys_GetData_FN     = B2_GameSys_GetGameData;
B2_OW_PokePara_GetParam_FN   = B2_PokePara_GetParam;
B2_OW_PokePara_Decrypt_FN    = 0x0201CC0D;
B2_OW_PokePara_Encrypt_FN    = 0x0201CC4D;
B2_EncounterSystem_Create_FN = 0x021A1641;
B2_Field_GetPlayerStateZoneID_FN = 0x021804D9;
B2_IsPosOccupiedByActor_FN   = 0x021A278D;
B2_OW_PokeParty_FirstReady_FN = 0x0201FEE9;
B2_OW_PokeParty_GetPkm_FN    = B2_PokeParty_GetPkm;
B2_OW_EventWork_GetPtr_FN    = B2_EventWork_GetWorkPtr;
B2_OW_HID_Pressed_FN         = B2_GCTX_HIDGetPressedKeys;
B2_OW_Field_CanMenu_FN       = B2_Field_CanOpenMenu;
B2_OW_RTC_GetDate_FN         = B2_RTC_GetDate;
B2_OW_SaveData_GetConfig_FN  = B2_SaveData_GetConfig;
BB2_OW_ORIG_FIELD_TICK_SYM   = 0x01FFFE5D;
B2_OW_RepelInactive_SYM      = 0x01FFFEED;

/* Direct Thumb BL symbols for capture_swap.c ARM9 helpers */
CS_GFL_HeapAllocMemory       = B2_GFL_HeapAllocate;
CS_GFL_HeapFreeMemory        = B2_GFL_HeapFree;
CS_GMEVENT_Create            = 0x02016CB5;
CS_GMEVENT_GetWork           = 0x02016EDD;
CS_GMEVENT_CallEvent         = 0x02016D69;
CS_GMEVENT_CallSubProc       = 0x02016E39;
CS_EventCall_PokeList        = 0x020197D9;
CS_PokeList_AllocParam       = 0x02034C55;
CS_GameData_GetParty         = OW_GameData_GetParty_FN;
CS_GameData_GetBoxData       = 0x02017365;
CS_GameData_GetSeason        = B2_GameData_GetSeason;
CS_GameData_GetZukanSave     = 0x0200D191;
CS_ZukanSave_GetFlag         = 0x0200D1AD;
CS_PokeParty_GetPkmCount     = B2_PokeParty_GetPkmCount;
CS_PokeParty_Add             = 0x0201FD6D;
CS_PokeParty_GetMemberPointer = B2_PokeParty_GetPkm;
CS_PokeParty_SetMember       = 0x0201FF15;
CS_PokeParty_SetSlotFlag     = 0x0202015D;
CS_PokemonParam_GetPPP       = 0x0201D621;
CS_CheckEvolveSpecies        = 0x02020789;
CS_BoxData_GetCurrentTray    = 0x0200795D;
CS_BoxData_SearchEmptySlot   = 0x02007995;
CS_BoxData_PutPokemon        = 0x02007795;
CS_GFL_MsgDataCreate         = B2_GFL_MsgDataCreate;
CS_GFL_MsgDataLoadStrbufNew  = B2_GFL_MsgDataLoadStrbufNew;
CS_GFL_MsgDataDelete         = B2_GFL_MsgDataDelete;
CS_GFL_StrBufFree            = B2_GFL_StrBufFree;
CS_WordSet_RegisterPokeNick  = 0x02024465;
CS_WordSet_RegisterBoxName   = 0x0202470D;
CS_GFL_WordSetFormatStrbuf   = B2_GFL_WordSetFormatStrbuf;
CS_GFL_UI_CheckTouchOrKey    = 0x0203D555;
CS_GFL_SoundBGMGetID         = 0x0200592D;
CS_GFL_SoundBGMPlay          = 0x02005DF5;
CS_GFL_SoundBGMFadeOut       = 0x02005EA1;
CS_GFL_SoundBGMIsPlaying     = 0x02005FA9;
CS_OV297_SubTick_Orig        = 0x021F4D29;
CS_OV168_BtlYesNo_Setup      = 0x021EAA3D;
CS_OV168_BtlYesNo_Tick       = 0x021EA4F5;
CS_OV165_IsEgg_Orig          = 0x0219F4B9;

/* bag_autosort.c */
B2_BagSave_GetPocketPtr              = 0x020080FD;
B2_BagSave_SortItemBlocks            = 0x020086C1;
B2_PML_ItemArcHandleCreate           = 0x02026721;
B2_PML_ItemArcHandleReadFile         = 0x0202672D;
B2_PML_ItemGetParam                  = 0x02026821;
B2_PML_ItemGetTMMoveID               = 0x02026AE5;
B2_BB2_ItemGetTMBitMask              = 0x0221356F;
B2_GFL_ArcSystemReadHeapNew          = 0x0204A935;
B2_GFL_ArcToolFree                   = 0x0204AB0D;

/* battle_info.c */
B2_AL4_BattleViewGauge_Main          = 0x02221731;
B2_AL4_BattleViewGauge_Exit          = 0x02221741;
B2_AL4_GetMoveType                   = 0x0221183D;
B2_OV167_GetTypePairEff              = 0x021BD1B1;
B2_OV167_StartTargetSelect           = 0x021CEF95;
B2_OV168_DrawMoveTiles               = 0x021ED81D;
B2_OV168_DrawTargetPanels            = 0x021EDC59;
B2_AppMenu_GetUINarcIdx              = 0x0202D7E1;
B2_AppMenu_GetTypePlttFile           = 0x0202D7E5;
B2_AppMenu_GetTypeCellFile           = 0x0202D7F9;
B2_AppMenu_GetTypeAnimFile           = 0x0202D7FD;
B2_GFL_ArcCreateHandle               = 0x0204AA31;
B2_GFL_ArcFreeHandle                 = B2_GFL_ArcToolFree;
B2_CLACT_UnitCreate                  = 0x0204BF1D;
B2_CLACT_UnitDelete                  = 0x0204BF99;
B2_CLACT_ActorCreate                 = 0x0204C041;
B2_CLACT_ActorDelete                 = 0x0204C109;
B2_CLACT_SetVisible                  = 0x0204C125;
B2_CLACT_IsVisible                   = 0x0204C139;
B2_CLACT_SetPos                      = 0x0204C141;
B2_CLACT_GetPos                      = 0x0204C179;
B2_CLACT_SetPalette                  = 0x0204C379;
B2_OV167_GetCompetitor               = 0x0219BED5;
B2_OV167_GetDexCaughtCount           = 0x0219BF89;
B2_OV167_EnumSideMons                = 0x0219BFE5;
B2_OV167_GetMonById                  = 0x0219D181;
B2_OV167_CheckMainFlag               = 0x0219DAC5;
B2_OV167_GetDarkGrassRate            = 0x021AF871;
B2_OV167_CalcBallRate                = 0x021AF8C5;
B2_OV167_GetSpecies                  = 0x021BAC45;
B2_OV167_GetStatus                   = B2_GetBattleMonStatus_FN;
B2_PML_PersonalGetParam              = B2_PML_PersonalGetParam_FN;
B2_PassPower_ApplyCapture            = 0x02013839;
B2_FX_Div                            = 0x02073DF1;
B2_FX_Sqrt                           = 0x02073E29;
B2_BmpWindow_GetBitmap_BI            = B2_BmpWindow_GetBitmap;
B2_OV286_DrawItemQty_Orig            = 0x021F470D;
B2_COL_LMUL                          = 0x022348DD;
QT_BagSave_GetPocketPtr              = B2_BagSave_GetPocketPtr;
QT_HID_GetPressedKeys                = B2_GCTX_HIDGetPressedKeys;
QT_TP_GetPointTrg                    = 0x0203DAC9;
QT_Snd_PlaySE                        = B2_Snd_PlaySE;
QT_BG_LoadScreenReq                  = 0x02044F91;
QT_BmpWindow_MakeTrans               = 0x02048245;
QT_GFL_StrBufFree                    = B2_GFL_StrBufFree;
QT_GFL_StrBufGetPtr                  = B2_GFL_StringBufGetStringPtr;
QT_GFL_MsgDataCreate                 = B2_GFL_MsgDataCreate;
QT_GFL_MsgDataDelete                 = B2_GFL_MsgDataDelete;
QT_GFL_MsgDataLoadStrBuf             = B2_GFL_MsgDataLoadStrbufNew;
QT_OV167_GetBag                      = 0x0219C955;
QT_OV167_GetFoeAliveCount            = 0x0219D3F9;
QT_OV167_ItemGetParam                = B2_ItemGetParam_FN;
QT_OV167_ActionParam_SetItem         = 0x021BDB81;
QT_OV167_CanThrowBallBlocked         = 0x021B4205;
QT_OV167_ReserveItem                 = 0x021B4585;
QT_OV167_ClearReservedItem           = 0x021B4639;
QT_OV167_ClientChangeState           = 0x021B2169;
QT_OV167_CloseRootMenu               = 0x021CF029;
QT_OV167_CheckRootMenuResult         = 0x021CF031;
QT_OV167_CommitBagItem               = 0x021CF915;
QT_Col_StartRootMenu                 = 0x02233861;
QT_Col_Nuzlocke_CatchBlocked         = 0x02234469;

/* battle_scan.c */
NativePlayerClient                   = 0x021B9175;
NativeMultiBattle                    = 0x0219BEED;
NativePartySlot                      = 0x021F9AE1;
NativeCanSwitch                      = 0x021FA0E1;
NativeSwitchMessage                  = 0x021FA159;

/* bw1_trainers.c */
BB2_GFL_G3DManagerDeleteScene        = 0x02049F4D;
BB2_GFL_G3DManagerGetActor           = 0x0204A5C1;
BB2_G3DActor_EnableAnim              = 0x02049975;
BB2_G3DActor_DisableAnim             = 0x02049995;
BB2_IntroScene_PlayAnim              = 0x021A3ABD;
BB2_IntroScene_IsAnimDone            = 0x021A3B01;
BB2_ORIG_SKIN_LOOKUP                 = 0x022159B5;
BB2_ARCSYS_SEEK_AND_SIZE             = 0x0204A871;

/* difficulty_rules.c */
B2_BattleClient_LoadAIItems          = 0x021B91B1;
B2_BattleSetup_GetBattleType         = B2_OV167_GetCompetitor;
B2_OV167_BattleMon_GetLevel          = B2_GetBattleMonStat_FN;
B2_AL4_TrainerParty_Orig             = 0x02216AB9;
B2_ArcTool_LoadData_3                = B2_GFL_ArcSystemReadHeapNew;
B2_BmpWindow_CreateDynamic_DR        = 0x020480C1;
B2_BmpWindow_FlushMap_DR             = 0x0204826D;
B2_BmpWindow_FlushChar_DR            = 0x02048245;
B2_PrintQueue_Main_DR                = 0x02021A3D;
B2_PrintQueue_IsEmpty_DR             = 0x02021C0D;
B2_PrintQueue_IsBmpQueued_DR         = 0x02021C1D;
B2_PrintQueue_PrintColor_DR          = 0x02021C7D;
B2_BGSystem_QueueScriptLoad_DR       = 0x02045B7D;
B2_BGSystem_MoveBGRequest_DR         = 0x02045E1D;
B2_OV162_OpenNewGameWarning          = 0x0219FA91;
B2_OV162_CloseNotice                 = 0x0219FBF5;
B2_OV162_DrawFrame                   = 0x0219F949;
B2_OV162_SetItemActorsVisible        = 0x0219F8C9;
B2_OV162_SetItemPalette              = 0x0219F5CD;
B2_OV162_GetScreenRow                = 0x0219F5FD;
B2_OV162_WipeOut                     = 0x0219FFA9;
B2_OV162_NewGame_ImportOutside       = 0x02233D95;

/* mega_pokedex.c */
B2_AL4_FormDescMsgId_Orig            = 0x021FE1CD;
B2_AL4_RegDexForm_Orig               = 0x021FD275;
B2_AL4_SetExtFormSeen                = 0x02204009;

/* quick_save.c */
B2_PrintQueue_Print                  = 0x02021C55;
B2_WordSet_CreateDefault             = 0x020241D5;
B2_WordSet_Free                      = 0x02024275;
B2_WordSet_CopyPlayerName            = 0x020245A9;
B2_BmpWindow_DrawFrame               = 0x02024E81;
B2_BmpWindow_Transfer1               = QT_BmpWindow_MakeTrans;
B2_BmpWindow_Transfer2               = 0x0204826D;
B2_BmpWindow_Transfer3               = 0x020484D5;
B2_OV12_EventSave_Update             = 0x02163B39;
B2_OV12_Report_PrintMessage          = 0x02163F39;
B2_OV12_Report_UpdatePrintQueue      = 0x02164111;
B2_OV36_MsgBG_GetFont                = 0x0218799D;

/* ui_themes.c */
B2_GetUnpackedPaletteData            = 0x020602D9;
B2_MedalBox_GetRank                  = 0x0200FA4D;
B2_TC_InitRank                       = 0x021A9C81;
B2_TC_LoadCardPalette                = 0x021A7CDD;
B2_TC_GetFrontChar                   = 0x021A7EA1;
B2_TC_GetFrontScreen                 = 0x021A7EB1;
B2_TC_LoadBackScreen                 = 0x021A80D9;
B2_PrintQueue_PrintColor             = 0x02021C7D;
B2_GFL_BGSetScriptPalNum             = 0x0204566D;
B2_GFL_BGQueueScriptLoad             = 0x02045B7D;
B2_GFL_G3DManagerNewScene            = 0x02049E01;
B2_GFL_BGLoadNCLRDefault             = 0x0204B0B9;
B2_GFL_G2DIOReadFileById             = 0x0204B4E5;
B2_GFL_G2DIOReadFileByArc            = 0x0204B601;
B2_CLACT_LoadPlttDataFromArc         = 0x02215AB5;
B2_CLACT_ResSetupPlttRange           = 0x0204D9F5;
B2_BB2_InitArcHandle                 = 0x02215A51;

/* party_rename.c */
LaunchApp                            = 0x02016A99;
TouchPressed                         = QT_TP_GetPointTrg;
PartyFromSave                        = OW_GameData_GetParty_FN;
B2_Status_HandleTouch                = 0x021B41E1;
B2_GetProcManagerState               = 0x02016AD5;
B2_NameEntryParam_Free               = 0x02165AE9;
B2_Rename_GetSaveData                = B2_GameData_GetSaveData_FN;
B2_GetTrainerGameInfo                = 0x0200C839;
B2_SetupPokemonNameEntry             = 0x02165A4D;

/* stability_fixes.c */
B2_InitSaveBlkCallbacks              = 0x0203AD95;
B2_EraseSave                         = 0x022043F9;
B2_G3DActor_SetAnimFrame             = 0x020499E5;
B2_FieldScriptEnv_GetScriptWork      = 0x02155185;

/* hm_field.c */
HM_GameData_GetParty                 = OW_GameData_GetParty_FN;
HM_GameData_GetBag                   = 0x02017355;
HM_BagSave_CheckAmount               = 0x02008475;
HM_PML_ItemGetTMBitMask              = 0x02026B41;
HM_CanPkmLearnTM                     = 0x0201D8DD;
HM_OV12_ScriptReadVar                = 0x021548E9;
HM_OV12_ScriptReadAny                = 0x02154911;
HM_OV12_FieldScriptEnv_GetGameData   = 0x02155175;
HM_OV12_CheckAllowHMEvent            = 0x021593FD;
HM_OV12_EventFly_Check               = 0x02159685;
HM_AL4_PartyListMenu_SetItems        = 0x02212885;
HM_COL_PartyList_DoMenuItem          = 0x02234199;
HM_OV207_SkillHandleKeys             = 0x021B9805;
HM_OV207_GetBoxPkm                   = 0x021B4D9D;
HM_OV207_SetDecrypted                = 0x021B4E0D;
HM_OV207_SelectMove                  = 0x021BA2D5;
HM_OV207_LoadPlate                   = 0x021BA641;
HM_OV207_UnloadPlate                 = 0x021BA859;
HM_OV207_GetPlatePos                 = 0x021BA8C5;
HM_OV207_SetPlateAnim                = 0x021BA8E9;
HM_PML_PkmGetParam                   = 0x0201CD89;
HM_PML_PkmSetParam                   = 0x0201CD41;
HM_PML_PkmSetMove                    = 0x0201D22D;
HM_HID_GetPressedKeys                = 0x0203DEFD;
HM_SoundSEPlay                       = 0x02006255;
HM_CellActor_SetSurfacePos           = 0x0204C141;
HM_CellActor_SetVisible              = 0x0204C125;
HM_CellActor_RestartAnim             = 0x0204C56D;
HM_PrintQueue_PrintColor             = 0x02021C7D;
GymStatApplied = 0x021AB375;
