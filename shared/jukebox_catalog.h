#ifndef BB2_SHARED_JUKEBOX_CATALOG_H
#define BB2_SHARED_JUKEBOX_CATALOG_H

#include <stdint.h>

/*
 * Shared In-Game Jukebox Catalog & Override Policy (NDS ARM5TE + New 3DS ARM11).
 * Originated from Boundless Black 2 Deluxe Edition (by CharizardMT), audited
 * against OST V26 so every track ID resolves to a live SSEQ or STRM.
 *
 * Persistence: stored as a u16 BGM ID (0 = Default) in B2DEXEXT 'RGNV' EventWork
 * 0x51FF (offset 0x1FE in sRgnvBuf; NDS RAM 0x0220C0DA). Saves/loads bit-for-bit
 * across NDS, New 3DS, and LiveSync with zero Save ABI changes.
 */

#define BB2_JUKEBOX_TRACK_COUNT  242u
#define BB2_JUKEBOX_CAT_COUNT    11u
#define BB2_JUKEBOX_MAX_BGM_ID   0x0BCBu
#define BB2_JUKEBOX_RGNV_WORK    0x51FFu
#define BB2_JUKEBOX_RGNV_OFF     0x01FEu
#define BB2_JUKEBOX_NDS_RAM_ADDR      0x0220C0DAu
#define BB2_JUKEBOX_NDS_ZONE_BGM_ADDR 0x022439FCu

/* Returns 1 if seq_id is an overridable field/battle/event BGM (excludes silence, title, intro, ending, fanfares). */
static inline int bb2_jukebox_is_overridable_bgm(uint16_t seq_id) {
    int in_range = (seq_id >= 0x03E7u && seq_id <= 0x0513u) ||
                   (seq_id >= 0x0970u && seq_id <= 0x09B9u) ||
                   (seq_id >= 0x0B94u && seq_id <= 0x0BCBu);
    if (!in_range) return 0;
    if (seq_id == 0x03EBu || seq_id == 0x03ECu || seq_id == 0x03EFu ||
        seq_id == 0x03F8u || seq_id == 0x0493u) {
        return 0;
    }
    return 1;
}

/* CHANGE and PREPARE carry field music. PLAY also carries temporary battle themes. */
static inline int bb2_jukebox_should_remember_field_bgm(uint32_t cmd, uint16_t bgm, uint16_t track) {
    return (cmd == 5u || cmd == 6u) && bgm != track;
}

/* Returns 1 if seq_id is a selectable Jukebox track (includes Title/Theme/Ending; excludes NULL/system IDs). */
static inline int bb2_jukebox_is_selectable_bgm(uint16_t seq_id) {
    int in_range = (seq_id >= 0x03E7u && seq_id <= 0x050Cu) ||
                   (seq_id >= 0x0970u && seq_id <= 0x09B9u) ||
                   (seq_id >= 0x0B94u && seq_id <= 0x0BCBu);
    if (!in_range) return 0;
    if (seq_id == 0x03ECu || seq_id == 0x0493u ||
        seq_id == 0x050Au || seq_id == 0x050Bu) {
        return 0;
    }
    return 1;
}

#ifdef BB2_JUKEBOX_INCLUDE_CATALOG

static const uint16_t kBb2JukeboxTrackIds[BB2_JUKEBOX_TRACK_COUNT] = {
    0x0000u, 0x03FAu, 0x03FBu, 0x03FCu, 0x03FDu, 0x03FEu, 0x03FFu, 0x0400u, 0x0401u, 0x0402u, 0x0403u, 0x0404u,
    0x0405u, 0x0406u, 0x0407u, 0x0408u, 0x0409u, 0x040Au, 0x040Bu, 0x040Cu, 0x0450u, 0x0451u, 0x0452u, 0x04A2u,
    0x04A3u, 0x040Du, 0x040Eu, 0x0412u, 0x0416u, 0x041Au, 0x041Eu, 0x0498u, 0x049Cu, 0x04A0u, 0x041Fu, 0x0420u,
    0x0421u, 0x0422u, 0x0423u, 0x04AFu, 0x0424u, 0x0425u, 0x0428u, 0x0429u, 0x042Au, 0x042Bu, 0x042Cu, 0x042Du,
    0x042Eu, 0x042Fu, 0x0430u, 0x0431u, 0x0432u, 0x04B0u, 0x04B1u, 0x04B2u, 0x04C9u, 0x0453u, 0x0433u, 0x0434u,
    0x0435u, 0x0436u, 0x0437u, 0x0438u, 0x0439u, 0x043Au, 0x043Bu, 0x043Cu, 0x043Du, 0x04A1u, 0x04A4u, 0x04A5u,
    0x04A6u, 0x04A7u, 0x04A8u, 0x04A9u, 0x04AAu, 0x04ABu, 0x04ACu, 0x04ADu, 0x04AEu, 0x04F5u, 0x04F6u, 0x04F7u,
    0x0426u, 0x0427u, 0x0448u, 0x0449u, 0x044Au, 0x044Bu, 0x04C4u, 0x04C5u, 0x04C6u, 0x03EBu, 0x03EFu, 0x03F0u,
    0x03F3u, 0x03F4u, 0x03F5u, 0x03F6u, 0x03F7u, 0x03F8u, 0x043Fu, 0x0440u, 0x0443u, 0x0444u, 0x0445u, 0x0446u,
    0x044Du, 0x044Fu, 0x0488u, 0x048Eu, 0x048Fu, 0x0490u, 0x0491u, 0x04D5u, 0x04D6u, 0x04F2u, 0x0509u, 0x0468u,
    0x0469u, 0x046Au, 0x046Bu, 0x046Cu, 0x046Du, 0x046Eu, 0x046Fu, 0x0470u, 0x0471u, 0x0472u, 0x0473u, 0x0477u,
    0x0478u, 0x0479u, 0x04DDu, 0x04DEu, 0x04DFu, 0x04E0u, 0x04E1u, 0x04E2u, 0x04E3u, 0x04E4u, 0x04E5u, 0x04E6u,
    0x04E7u, 0x04E9u, 0x04EAu, 0x04EBu, 0x04ECu, 0x04EDu, 0x04EEu, 0x04F9u, 0x04FAu, 0x04FBu, 0x04FCu, 0x04FDu,
    0x04FEu, 0x04FFu, 0x0500u, 0x0501u, 0x0502u, 0x0503u, 0x0504u, 0x0505u, 0x0506u, 0x0507u, 0x0508u, 0x050Cu,
    0x047Du, 0x047Eu, 0x0480u, 0x0970u, 0x0971u, 0x0973u, 0x0974u, 0x0975u, 0x0976u, 0x0977u, 0x0979u, 0x097Cu,
    0x097Du, 0x097Eu, 0x097Fu, 0x0980u, 0x0981u, 0x0982u, 0x0983u, 0x0984u, 0x0985u, 0x0986u, 0x0987u, 0x0989u,
    0x098Au, 0x098Bu, 0x098Du, 0x098Fu, 0x0992u, 0x0993u, 0x0995u, 0x0996u, 0x0997u, 0x0998u, 0x0999u, 0x099Bu,
    0x099Du, 0x099Eu, 0x099Fu, 0x09A0u, 0x09A1u, 0x09A3u, 0x09A5u, 0x09A7u, 0x09A9u, 0x09ABu, 0x09ACu, 0x09AEu,
    0x09AFu, 0x09B1u, 0x09B2u, 0x09B3u, 0x09B9u, 0x0B94u, 0x0B95u, 0x0B96u, 0x0B97u, 0x0B98u, 0x0B99u, 0x0B9Au,
    0x0B9Bu, 0x0BA5u, 0x0BA6u, 0x0BA7u, 0x0BA8u, 0x0BA9u, 0x0BAAu, 0x0BABu, 0x0BACu, 0x0BB0u, 0x0BB1u, 0x0BB2u,
    0x0BB3u, 0x0BB4u,
};

static const uint16_t kBb2JukeboxNameOffs[BB2_JUKEBOX_TRACK_COUNT] = {
       0u,   14u,   26u,   40u,   53u,   67u,   84u,  101u,  118u,  135u,  149u,  162u,
     176u,  189u,  204u,  220u,  233u,  250u,  267u,  278u,  291u,  305u,  319u,  333u,
     346u,  359u,  367u,  384u,  401u,  418u,  435u,  443u,  461u,  479u,  488u,  504u,
     521u,  537u,  552u,  567u,  582u,  597u,  616u,  628u,  633u,  646u,  660u,  669u,
     683u,  690u,  705u,  720u,  737u,  748u,  758u,  768u,  780u,  794u,  808u,  818u,
     835u,  848u,  861u,  880u,  893u,  906u,  924u,  941u,  953u,  970u,  978u,  989u,
    1000u, 1007u, 1026u, 1045u, 1056u, 1068u, 1080u, 1092u, 1105u, 1119u, 1133u, 1147u,
    1161u, 1165u, 1179u, 1194u, 1209u, 1217u, 1230u, 1241u, 1251u, 1262u, 1275u, 1289u,
    1302u, 1308u, 1316u, 1324u, 1331u, 1344u, 1351u, 1366u, 1381u, 1391u, 1403u, 1417u,
    1431u, 1440u, 1453u, 1467u, 1487u, 1507u, 1516u, 1525u, 1538u, 1554u, 1567u, 1587u,
    1600u, 1620u, 1635u, 1650u, 1661u, 1667u, 1682u, 1696u, 1708u, 1720u, 1741u, 1750u,
    1769u, 1787u, 1798u, 1811u, 1826u, 1839u, 1854u, 1867u, 1882u, 1896u, 1912u, 1929u,
    1936u, 1946u, 1962u, 1973u, 1990u, 1998u, 2009u, 2017u, 2036u, 2050u, 2069u, 2088u,
    2103u, 2115u, 2128u, 2142u, 2155u, 2170u, 2183u, 2196u, 2207u, 2224u, 2244u, 2263u,
    2278u, 2288u, 2298u, 2308u, 2321u, 2333u, 2344u, 2360u, 2373u, 2390u, 2404u, 2417u,
    2427u, 2444u, 2457u, 2471u, 2478u, 2493u, 2510u, 2516u, 2531u, 2551u, 2561u, 2579u,
    2600u, 2616u, 2630u, 2641u, 2651u, 2662u, 2676u, 2689u, 2700u, 2714u, 2728u, 2741u,
    2755u, 2770u, 2779u, 2788u, 2797u, 2806u, 2815u, 2824u, 2833u, 2847u, 2859u, 2874u,
    2887u, 2900u, 2912u, 2930u, 2942u, 2963u, 2977u, 2995u, 3012u, 3033u, 3053u, 3072u,
    3090u, 3107u, 3118u, 3134u, 3150u, 3161u, 3174u, 3190u, 3208u, 3228u, 3249u, 3265u,
    3284u, 3298u,
};

static const char kBb2JukeboxNamePool[] =
    "Default (Off)\0"
    "Nuvema Town\0"
    "Accumula Town\0"
    "Anville Town\0"
    "Lacunosa Town\0"
    "Undella (Spring)\0"
    "Undella (Summer)\0"
    "Undella (Autumn)\0"
    "Undella (Winter)\0"
    "Striaton City\0"
    "Nacrene City\0"
    "Castelia City\0"
    "Nimbasa City\0"
    "Driftveil City\0"
    "Mistralton City\0"
    "Icirrus City\0"
    "Opelucid (Black)\0"
    "Opelucid (White)\0"
    "Black City\0"
    "White Forest\0"
    "City Theme 12\0"
    "City Theme 13\0"
    "City Theme 14\0"
    "Town Theme 6\0"
    "Town Theme 7\0"
    "Route A\0"
    "Route B (Spring)\0"
    "Route C (Spring)\0"
    "Route D (Spring)\0"
    "Route E (Spring)\0"
    "Route F\0"
    "Route 19 (Spring)\0"
    "Route 22 (Spring)\0"
    "Route 23\0"
    "Skyarrow Bridge\0"
    "Driftveil Bridge\0"
    "Tubeline Bridge\0"
    "Village Bridge\0"
    "Bridge Theme 5\0"
    "Bridge Theme 6\0"
    "Pokemon Center\0"
    "Shopping Mall Nine\0"
    "Juniper Lab\0"
    "Gate\0"
    "Gear Station\0"
    "Battle Subway\0"
    "Pal Park\0"
    "Pleasure Boat\0"
    "Palace\0"
    "United Nations\0"
    "Pokemon League\0"
    "Pokemon League 2\0"
    "N's Castle\0"
    "PWT Lobby\0"
    "PWT Arena\0"
    "PWT Fanfare\0"
    "Data Transfer\0"
    "Musical Field\0"
    "Dreamyard\0"
    "Chargestone Cave\0"
    "Cold Storage\0"
    "Relic Castle\0"
    "Dragonspiral Tower\0"
    "Cave Theme 6\0"
    "Victory Road\0"
    "Black Tower Lobby\0"
    "White Tree Lobby\0"
    "Black Tower\0"
    "White Treehollow\0"
    "Volcano\0"
    "Dungeon 22\0"
    "Dungeon 23\0"
    "Sewers\0"
    "Dungeon 24 (White)\0"
    "Dungeon 24 (Black)\0"
    "Dungeon 25\0"
    "Hideout (F)\0"
    "Hideout (L)\0"
    "Hideout (G)\0"
    "Regi Chamber\0"
    "Dungeon (Uma)\0"
    "Giant Chasm 1\0"
    "Giant Chasm 2\0"
    "Giant Chasm 3\0"
    "Gym\0"
    "Driftveil Gym\0"
    "Electric Gym 1\0"
    "Electric Gym 2\0"
    "Bug Gym\0"
    "Poison Gym 1\0"
    "Flying Gym\0"
    "Water Gym\0"
    "Dragon Gym\0"
    "Title Screen\0"
    "Pokemon Theme\0"
    "Starting Out\0"
    "Trade\0"
    "Bicycle\0"
    "Surfing\0"
    "Diving\0"
    "Hall of Fame\0"
    "Ending\0"
    "Cheren's Theme\0"
    "Bianca's Theme\0"
    "N's Theme\0"
    "Seven Sages\0"
    "Ghetsis (New)\0"
    "Ancient Theme\0"
    "Champion\0"
    "Ferris Wheel\0"
    "Shirona Event\0"
    "Legend Born (Black)\0"
    "Legend Born (White)\0"
    "N's Room\0"
    "Epilogue\0"
    "Hugh's Theme\0"
    "Colress's Theme\0"
    "Plasma Event\0"
    "Black Credits Theme\0"
    "Wild Pokemon\0"
    "Strong Wild Pokemon\0"
    "Trainer Battle\0"
    "Subway Trainer\0"
    "Gym Leader\0"
    "Rival\0"
    "Vs Legend (DP)\0"
    "Vs Elite Four\0"
    "Vs Champion\0"
    "Vs N (B2W2)\0"
    "Vs Swords of Justice\0"
    "Vs Regis\0"
    "Vs Roaming Pokemon\0"
    "Vs Static Pokemon\0"
    "Vs Shirona\0"
    "Kanto Leader\0"
    "Kanto Champion\0"
    "Johto Leader\0"
    "Johto Champion\0"
    "Hoenn Leader\0"
    "Hoenn Champion\0"
    "Sinnoh Leader\0"
    "Sinnoh Champion\0"
    "Vs Champion (BW)\0"
    "Vs PWT\0"
    "Vs Kyurem\0"
    "Vs Plasma (New)\0"
    "Vs Colress\0"
    "Vs Ghetsis (New)\0"
    "Vs Iris\0"
    "Vs Drayden\0"
    "Vs Hugh\0"
    "Dialga/Palkia (Pt)\0"
    "Giratina (Pt)\0"
    "Galactic Boss (Pt)\0"
    "Team Galactic (Pt)\0"
    "Lake Trio (Pt)\0"
    "Arceus (Pt)\0"
    "Heatran (Pt)\0"
    "Raikou (HGSS)\0"
    "Entei (HGSS)\0"
    "Suicune (HGSS)\0"
    "Ho-Oh (HGSS)\0"
    "Lugia (HGSS)\0"
    "Rival (Pt)\0"
    "Gym Leaders (Pt)\0"
    "Kimono Girls (HGSS)\0"
    "Team Rocket (HGSS)\0"
    "Gladion Battle\0"
    "Victory 2\0"
    "Victory 3\0"
    "Victory 5\0"
    "Arceus Event\0"
    "Azalea Town\0"
    "Bell Tower\0"
    "Blackthorn City\0"
    "Burned Tower\0"
    "Cherrygrove City\0"
    "Cianwood City\0"
    "Cyrus Battle\0"
    "Dark Cave\0"
    "Distortion World\0"
    "Dragon's Den\0"
    "Ecruteak City\0"
    "Eusine\0"
    "Goldenrod City\0"
    "Goldenrod Arcade\0"
    "Ho-Oh\0"
    "Indigo Plateau\0"
    "Johto Champion (HG)\0"
    "Johto Gym\0"
    "Johto Leader (HG)\0"
    "Johto Pokemon Center\0"
    "Johto Poke Mart\0"
    "Johto Trainer\0"
    "Johto Wild\0"
    "Kalos Gym\0"
    "Lighthouse\0"
    "Mahogany Town\0"
    "Mother Beast\0"
    "Mt. Mortar\0"
    "National Park\0"
    "New Bark Town\0"
    "Olivine City\0"
    "Rocket Battle\0"
    "Rocket Hideout\0"
    "Route 27\0"
    "Route 29\0"
    "Route 30\0"
    "Route 32\0"
    "Route 34\0"
    "Route 38\0"
    "Route 42\0"
    "Ruins of Alph\0"
    "Safari Road\0"
    "Silver (Rival)\0"
    "Sinjoh Ruins\0"
    "Sprout Tower\0"
    "Ultra Space\0"
    "Victory Road (HG)\0"
    "Violet City\0"
    "Platinum Game Corner\0"
    "Deoxys Battle\0"
    "XY Special Battle\0"
    "XY Legend Battle\0"
    "Alola Special Battle\0"
    "Alola Legend Battle\0"
    "Ultra Beast Battle\0"
    "Alola Wild Battle\0"
    "Alola Elite Four\0"
    "Team Flare\0"
    "Team Flare Boss\0"
    "Lusamine Battle\0"
    "Team Skull\0"
    "Guzma Battle\0"
    "Necrozma Battle\0"
    "ORAS Rival Battle\0"
    "Hoenn Legend Battle\0"
    "Eusine Battle (HGSS)\0"
    "XY Rival Battle\0"
    "XY Champion Battle\0"
    "XY PSS Battle\0"
    "XY AZ Battle\0";

static const uint16_t kBb2JukeboxCatBounds[BB2_JUKEBOX_CAT_COUNT + 1u] = {
    0u, 1u, 25u, 40u, 58u, 84u, 93u, 119u, 168u, 171u, 221u, 242u
};

static const char *const kBb2JukeboxCatNames[BB2_JUKEBOX_CAT_COUNT] = {
    "Default",
    "Towns & Cities",
    "Routes",
    "Buildings",
    "Caves & Dungeons",
    "Gyms",
    "Story & Events",
    "Battles",
    "Victory",
    "Johto & Sinnoh",
    "OST Streams",
};

static inline uint32_t bb2_jukebox_find_track_index(uint16_t bgm_id) {
    if (bgm_id == 0u) return 0u;
    for (uint32_t i = 1u; i < BB2_JUKEBOX_TRACK_COUNT; ++i) {
        if (kBb2JukeboxTrackIds[i] == bgm_id) return i;
    }
    return 0u;
}

static inline uint16_t bb2_jukebox_sanitize_id(uint16_t raw_id) {
    if (raw_id == 0u) return 0u;
    return (bb2_jukebox_find_track_index(raw_id) != 0u) ? raw_id : 0u;
}

static inline const char *bb2_jukebox_track_name(uint32_t idx) {
    if (idx >= BB2_JUKEBOX_TRACK_COUNT) return kBb2JukeboxNamePool;
    return kBb2JukeboxNamePool + kBb2JukeboxNameOffs[idx];
}

static inline uint32_t bb2_jukebox_track_category(uint32_t idx) {
    for (uint32_t c = 0u; c < BB2_JUKEBOX_CAT_COUNT; ++c) {
        if (idx >= kBb2JukeboxCatBounds[c] && idx < kBb2JukeboxCatBounds[c + 1u]) return c;
    }
    return 0u;
}

static inline char bb2_jukebox_ascii_lower(char c) {
    return (c >= 'A' && c <= 'Z') ? (char)(c + 32) : c;
}

/* Case-insensitive substring search (empty query matches everything). */
static inline int bb2_jukebox_name_matches(const char *name, const char *query) {
    if (!query || query[0] == '\0') return 1;
    for (const char *p = name; *p != '\0'; ++p) {
        const char *a = p;
        const char *b = query;
        while (*a != '\0' && *b != '\0' && bb2_jukebox_ascii_lower(*a) == bb2_jukebox_ascii_lower(*b)) {
            ++a;
            ++b;
        }
        if (*b == '\0') return 1;
    }
    return 0;
}

#else

static inline uint16_t bb2_jukebox_sanitize_id(uint16_t raw_id) {
    return bb2_jukebox_is_selectable_bgm(raw_id) ? raw_id : 0u;
}

#endif /* BB2_JUKEBOX_INCLUDE_CATALOG */
#endif /* BB2_SHARED_JUKEBOX_CATALOG_H */
