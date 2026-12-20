import { createSubscriber } from 'svelte/reactivity';
/** UI messages shared by the guide and companion. */

import {
  applyFullGuideTranslation,
  onTranslateBusyChange,
  onTranslationDataChange,
  preloadLangPacks,
} from './i18n-content';

export { onTranslateBusyChange, preloadLangPacks };

export type GuideLang = 'en' | 'fr' | 'it' | 'es' | 'ja';

const LANG_KEY = 'bb2_guide_lang_v1';

export const SUPPORTED_LANGS: ReadonlyArray<{ code: GuideLang; label: string }> = [
  { code: 'en', label: 'EN' },
  { code: 'fr', label: 'FR' },
  { code: 'it', label: 'IT' },
  { code: 'es', label: 'ES' },
  { code: 'ja', label: '日本語' },
];

export const DICT: Record<string, Record<GuideLang, string>> = {
  'proposal.paired': {
    en: 'Paired teams share a roster. Only moves and items can change.',
    fr: 'Les deux équipes partagent les mêmes Pokémon. Seuls les objets et les capacités peuvent changer.',
    it: 'Le due squadre hanno gli stessi Pokémon. Puoi cambiare solo le mosse e gli strumenti.',
    es: 'Ambos equipos tienen los mismos Pokémon. Solo puedes cambiar movimientos y objetos.',
    ja: '両チームのポケモンは共通です。変更できるのは技と持ち物だけです。',
  },
  'proposal.change': {
    en: 'Change at least one move or held item between Normal and Challenge.',
    fr: 'Modifiez au moins une capacité ou un objet tenu entre Normal et Challenge.',
    it: 'Cambia almeno una mossa o uno strumento tenuto tra Normal e Challenge.',
    es: 'Cambia al menos un movimiento u objeto equipado entre Normal y Challenge.',
    ja: 'Normal と Challenge で、技か持ち物を一つ以上変えてください。',
  },
  'proposal.size': {
    en: 'Party size does not fit this format.',
    fr: 'La taille de l’équipe ne convient pas à ce format.',
    it: 'Il numero di Pokémon non è adatto a questo formato.',
    es: 'El tamaño del equipo no es válido para este formato.',
    ja: 'この形式ではその数のポケモンを使えません。',
  },
  'proposal.trainer': {
    en: 'Choose an active route trainer and a supported mode.',
    fr: 'Choisissez un Dresseur de route actif et un mode compatible.',
    it: 'Scegli un Allenatore attivo sul percorso e una modalità supportata.',
    es: 'Elige un Entrenador de ruta activo y un modo compatible.',
    ja: '有効な道路のトレーナーと対応するモードを選んでください。',
  },
  'proposal.missing': {
    en: 'Missing reviewed tactic for this team.',
    fr: 'Aucune tactique vérifiée pour cette équipe.',
    it: 'Nessuna tattica verificata per questa squadra.',
    es: 'Falta una táctica revisada para este equipo.',
    ja: 'このチームには確認済みの戦術がありません。',
  },
  'error.indexedDb': {
    en: 'IndexedDB unavailable',
    fr: 'IndexedDB indisponible',
    it: 'IndexedDB non disponibile',
    es: 'IndexedDB no está disponible',
    ja: 'IndexedDBを利用できません',
  },
  'view.loadFailed': {
    en: 'This page could not load.',
    fr: 'Impossible de charger cette page.',
    it: 'Impossibile caricare questa pagina.',
    es: 'No se pudo cargar esta página.',
    ja: 'このページを読み込めませんでした。',
  },
  'view.loadFailedSub': {
    en: 'Check your connection and try again, or reload to fetch the latest version.',
    fr: 'Vérifiez votre connexion puis réessayez, ou rechargez pour obtenir la dernière version.',
    it: 'Controlla la connessione e riprova, oppure ricarica per ottenere la versione più recente.',
    es: 'Comprueba tu conexión e inténtalo de nuevo, o recarga para obtener la última versión.',
    ja: '接続を確認して再試行するか、再読み込みして最新版を取得してください。',
  },
  'view.updatedSub': {
    en: 'A newer version of the guide is available. Reload to open this page.',
    fr: 'Une version plus récente du guide est disponible. Rechargez pour ouvrir cette page.',
    it: 'È disponibile una versione più recente della guida. Ricarica per aprire questa pagina.',
    es: 'Hay una versión más reciente de la guía disponible. Recarga para abrir esta página.',
    ja: 'ガイドの新しいバージョンがあります。再読み込みしてこのページを開いてください。',
  },
  'view.retry': {
    en: 'Try again',
    fr: 'Réessayer',
    it: 'Riprova',
    es: 'Reintentar',
    ja: '再試行',
  },
  'view.reload': {
    en: 'Reload page',
    fr: 'Recharger la page',
    it: 'Ricarica pagina',
    es: 'Recargar página',
    ja: 'ページを再読み込み',
  },
  'error.saveCrc': {
    en: 'Incompatible or corrupted BB2 1 MiB save (90-block CRC16 validation failed).',
    fr: 'Sauvegarde BB2 de 1 MiB incompatible ou endommagée. Échec du contrôle CRC16 des 90 blocs.',
    it: 'Salvataggio BB2 da 1 MiB incompatibile o danneggiato. Verifica CRC16 dei 90 blocchi non riuscita.',
    es: 'Guardado de BB2 de 1 MiB incompatible o dañado. Falló la validación CRC16 de los 90 bloques.',
    ja: 'BB2 の 1 MiB のセーブデータに互換性がないか、破損しています。90ブロックの CRC16 検証に失敗しました。',
  },
  'error.codeTable': {
    en: 'Custom VCDIFF code tables are not supported.',
    fr: 'Les tables de codes VCDIFF personnalisées ne sont pas prises en charge.',
    it: 'Le tabelle di codici VCDIFF personalizzate non sono supportate.',
    es: 'No se admiten tablas de códigos VCDIFF personalizadas.',
    ja: 'カスタム VCDIFF コードテーブルには対応していません。',
  },
  'error.saveSize': {
    en: 'Unsupported save size. Expected 1 MiB Boundless Black 2 .sav/.srm or DeSmuME .dsv.',
    fr: 'Taille non prise en charge. Utilisez une sauvegarde Boundless Black 2 de 1 MiB au format .sav/.srm ou DeSmuME .dsv.',
    it: 'Dimensione non supportata. Usa un salvataggio Boundless Black 2 da 1 MiB in formato .sav/.srm o DeSmuME .dsv.',
    es: 'Tamaño no admitido. Usa un guardado de Boundless Black 2 de 1 MiB en formato .sav/.srm o DeSmuME .dsv.',
    ja: 'サイズが違います。1 MiBの Boundless Black 2 の .sav/.srm または DeSmuME の .dsv を選んでください。',
  },
  'error.patchSource': {
    en: 'No patch source provided.',
    fr: 'Aucun fichier de patch fourni.',
    it: 'Nessun file di patch fornito.',
    es: 'Falta el archivo del parche.',
    ja: 'パッチファイルが指定されていません。',
  },
  'error.overflow': {
    en: 'VCDIFF varint overflow',
    fr: 'Entier de taille variable VCDIFF trop grand',
    it: 'Intero a lunghezza variabile VCDIFF troppo grande',
    es: 'Entero de longitud variable VCDIFF demasiado grande',
    ja: 'VCDIFF の可変長整数が上限を超えています',
  },
  'error.addressEnd': {
    en: 'Unexpected EOF in VCDIFF address section',
    fr: 'Fin inattendue de la section des adresses VCDIFF',
    it: 'Fine imprevista della sezione degli indirizzi VCDIFF',
    es: 'Fin inesperado de la sección de direcciones VCDIFF',
    ja: 'VCDIFF のアドレスセクションが途中で終了しました',
  },
  'error.download': {
    en: 'No output payload available to download.',
    fr: 'Aucun fichier à télécharger.',
    it: 'Nessun file da scaricare.',
    es: 'No hay ningún archivo para descargar.',
    ja: 'ダウンロードできるファイルがありません。',
  },
  'error.decompress': {
    en: 'No DecompressionStream',
    fr: 'DecompressionStream indisponible',
    it: 'DecompressionStream non disponibile',
    es: 'DecompressionStream no está disponible',
    ja: 'DecompressionStream を利用できません',
  },
  'error.obs': {
    en: 'Copy transparent OBS Browser Source URL:',
    fr: 'Copiez l’URL de la source navigateur transparente pour OBS',
    it: 'Copia l’URL della sorgente browser trasparente per OBS',
    es: 'Copia la URL de la fuente de navegador transparente para OBS',
    ja: 'OBS の透過ブラウザソースの URL をコピーしてください',
  },
  'error.dexBlock': {
    en: 'Boundless Black 2 B2DEXEXT v1 Pokédex block not found in save file.',
    fr: 'Bloc Pokédex B2DEXEXT v1 de Boundless Black 2 absent de la sauvegarde.',
    it: 'Blocco Pokédex B2DEXEXT v1 di Boundless Black 2 non trovato nel salvataggio.',
    es: 'Falta el bloque de la Pokédex B2DEXEXT v1 de Boundless Black 2 en el archivo guardado.',
    ja: 'セーブデータに Boundless Black 2 の図鑑ブロック B2DEXEXT v1 がありません。',
  },
  'error.format': {
    en: 'Invalid format',
    fr: 'Format non valide',
    it: 'Formato non valido',
    es: 'Formato no válido',
    ja: '形式が正しくありません',
  },
  'error.streamEnd': {
    en: 'Unexpected EOF in VCDIFF stream',
    fr: 'Fin inattendue du flux VCDIFF',
    it: 'Fine imprevista del flusso VCDIFF',
    es: 'Fin inesperado del flujo VCDIFF',
    ja: 'VCDIFF ストリームが途中で終了しました',
  },
  'error.integerEnd': {
    en: 'Unexpected EOF reading VCDIFF varint',
    fr: 'Fin inattendue pendant la lecture d’un entier de taille variable VCDIFF',
    it: 'Fine imprevista durante la lettura di un intero a lunghezza variabile VCDIFF',
    es: 'Fin inesperado al leer un entero de longitud variable VCDIFF',
    ja: 'VCDIFF の可変長整数の読み取り中にファイルが終了しました',
  },
  'error.emptySave': {
    en: 'Empty save payload',
    fr: 'La sauvegarde est vide.',
    it: 'Il salvataggio è vuoto.',
    es: 'El archivo de guardado está vacío.',
    ja: 'セーブデータが空です。',
  },
  'error.guideRoot': {
    en: 'Missing guide root',
    fr: 'Élément racine du guide introuvable',
    it: 'Elemento radice della guida non trovato',
    es: 'No se encontró el elemento raíz de la guía',
    ja: 'ガイドのルート要素が見つかりません',
  },
  'error.sprites': {
    en: 'Incomplete sprite pack',
    fr: 'Pack de sprites incomplet',
    it: 'Pacchetto degli sprite incompleto',
    es: 'Paquete de sprites incompleto',
    ja: 'スプライトパックが不完全です',
  },
  'error.spriteHeader': {
    en: 'Incomplete sprite pack header',
    fr: 'En-tête du pack de sprites incomplet',
    it: 'Intestazione del pacchetto degli sprite incompleta',
    es: 'Cabecera del paquete de sprites incompleta',
    ja: 'スプライトパックのヘッダーが不完全です',
  },
  'error.storage': {
    en: 'PC storage is completely full (1,200/1,200)  -  cannot place extra record.',
    fr: 'Le PC est plein (1,200/1,200). Impossible d’ajouter un Pokémon.',
    it: 'Il PC è pieno (1,200/1,200). Non puoi aggiungere altri Pokémon.',
    es: 'El PC está lleno (1,200/1,200). No puedes añadir más Pokémon.',
    ja: 'パソコンがいっぱいです（1,200/1,200）。これ以上ポケモンを預けられません。',
  },
  'error.canvas': {
    en: 'Canvas unavailable',
    fr: 'Zone de dessin indisponible',
    it: 'Area di disegno non disponibile',
    es: 'Lienzo no disponible',
    ja: '描画領域を利用できません',
  },
  'error.overlay': {
    en: 'Map overlay unavailable',
    fr: 'Calque de la carte indisponible',
    it: 'Livello della mappa non disponibile',
    es: 'Capa del mapa no disponible',
    ja: 'マップのレイヤーを利用できません',
  },
  'error.router': {
    en: 'Router has not been initialized',
    fr: 'La navigation n’est pas initialisée',
    it: 'La navigazione non è stata inizializzata',
    es: 'La navegación no se ha inicializado',
    ja: 'ページ移動の初期化が完了していません',
  },
  'nav.walkthrough': { en: 'Walkthrough', fr: 'Aventure', it: 'Guida', es: 'Guía', ja: '攻略' },
  'nav.reference': { en: 'Reference', fr: 'Référence', it: 'Riferimento', es: 'Referencia', ja: 'データ' },
  'nav.pokedex': { en: 'Pokédex', fr: 'Pokédex', it: 'Pokédex', es: 'Pokédex', ja: '図鑑' },
  'nav.profile': { en: 'Profile', fr: 'Profil', it: 'Profilo', es: 'Perfil', ja: 'プロフィール' },
  'nav.patcher': { en: '3DS Patcher', fr: 'Patcheur 3DS', it: 'Patcher 3DS', es: 'Parcheador 3DS', ja: '3DSパッチ' },
  'nav.methodology': { en: 'Methodology', fr: 'Méthodologie', it: 'Metodologia', es: 'Metodología', ja: '設計方針' },
  'nav.credits': {
    en: 'Credits & Sources',
    fr: 'Crédits & Sources',
    it: 'Crediti e Fonti',
    es: 'Créditos y Fuentes',
    ja: 'クレジット・出典',
  },
  'nav.features': { en: 'Features', fr: 'Fonctionnalités', it: 'Funzioni', es: 'Funciones', ja: '機能一覧' },
  'nav.tutors': { en: 'Tutors', fr: 'Maîtres', it: 'Insegnam.', es: 'Tutores', ja: '教え技' },
  'nav.facilities': { en: 'Facilities', fr: 'Lieux', it: 'Strutture', es: 'Instalac.', ja: '施設' },
  'nav.worldMap': { en: 'World Map', fr: 'Carte', it: 'Mappa', es: 'Mapa', ja: 'マップ' },
  'nav.team': { en: 'Team', fr: 'Équipe', it: 'Squadra', es: 'Equipo', ja: '手持ち' },
  'nav.more': { en: 'More', fr: 'Plus', it: 'Altro', es: 'Más', ja: 'その他' },
  'nav.theme': { en: 'Theme', fr: 'Thème', it: 'Tema', es: 'Tema', ja: 'テーマ' },
  'nav.language': { en: 'Language', fr: 'Langue', it: 'Lingua', es: 'Idioma', ja: '言語' },
  'nav.auto': { en: 'Auto', fr: 'Auto', it: 'Auto', es: 'Auto', ja: '自動' },
  'nav.light': { en: 'Light', fr: 'Clair', it: 'Chiaro', es: 'Claro', ja: 'ライト' },
  'nav.dark': { en: 'Dark', fr: 'Sombre', it: 'Scuro', es: 'Oscuro', ja: 'ダーク' },
  'nav.search': { en: 'Search', fr: 'Rechercher', it: 'Cerca', es: 'Buscar', ja: '検索' },
  'nav.searchHint': {
    en: 'Search guide…',
    fr: 'Rechercher…',
    it: 'Cerca nella guida…',
    es: 'Buscar en la guía…',
    ja: 'ガイドを検索…',
  },
  'nav.searchWide': {
    en: 'Search Pokémon, moves, TMs, bosses, maps…',
    fr: 'Pokémon, capacités, CT, boss, cartes…',
    it: 'Pokémon, mosse, MT, boss, mappe…',
    es: 'Pokémon, movimientos, MT, jefes, mapas…',
    ja: 'ポケモン・技・技マシン・ボス・マップを検索…',
  },
  'nav.tracker': { en: 'Tracker', fr: 'Suivi', it: 'Progressi', es: 'Progreso', ja: '進捗' },

  'search.title': {
    en: 'Universal Guide Search',
    fr: 'Recherche Universelle',
    it: 'Ricerca Universale',
    es: 'Búsqueda Universal',
    ja: 'ガイド横断検索',
  },
  'search.placeholder': {
    en: 'Search Pokémon, moves, TMs, items, abilities, bosses, routes…',
    fr: 'Pokémon, capacités, CT, objets, talents, boss, zones…',
    it: 'Pokémon, mosse, MT, strumenti, abilità, boss, percorsi…',
    es: 'Pokémon, movimientos, MT, objetos, habilidades, jefes, rutas…',
    ja: 'ポケモン・技・技マシン・どうぐ・特性・ボス・マップを検索…',
  },
  'search.cat.all': { en: 'All', fr: 'Tout', it: 'Tutto', es: 'Todo', ja: 'すべて' },
  'search.cat.pokemon': { en: 'Pokémon', fr: 'Pokémon', it: 'Pokémon', es: 'Pokémon', ja: 'ポケモン' },
  'search.cat.move': { en: 'Moves', fr: 'Capacités', it: 'Mosse', es: 'Movimientos', ja: '技' },
  'search.cat.item': { en: 'Items', fr: 'Objets', it: 'Strumenti', es: 'Objetos', ja: 'どうぐ' },
  'search.cat.ability': { en: 'Abilities', fr: 'Talents', it: 'Abilità', es: 'Habilidades', ja: '特性' },
  'search.cat.trainer': { en: 'Trainers', fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
  'search.cat.location': { en: 'Locations', fr: 'Lieux', it: 'Luoghi', es: 'Lugares', ja: '場所' },
  'search.cat.section': { en: 'Guide', fr: 'Guide', it: 'Guida', es: 'Guía', ja: 'ガイド' },
  'search.recent': { en: 'Recent', fr: 'Récents', it: 'Recenti', es: 'Recientes', ja: '最近の履歴' },
  'search.quickJumps': {
    en: 'Quick Jumps',
    fr: 'Accès rapide',
    it: 'Accesso rapido',
    es: 'Accesos rápidos',
    ja: 'クイックジャンプ',
  },
  'search.clear': { en: 'Clear', fr: 'Effacer', it: 'Pulisci', es: 'Limpiar', ja: '消去' },
  'search.cancel': { en: 'Cancel', fr: 'Annuler', it: 'Chiudi', es: 'Cerrar', ja: '閉じる' },
  'search.noResults': {
    en: 'No matches found',
    fr: 'Aucun résultat',
    it: 'Nessun risultato',
    es: 'Sin resultados',
    ja: '該当なし',
  },

  'pf.tab.overview': {
    en: 'Overview & Sync',
    fr: 'Aperçu & Sync',
    it: 'Panoramica & Sync',
    es: 'Resumen y Sync',
    ja: '概要・同期',
  },
  'pf.tab.unova': {
    en: 'Unova Connect',
    fr: 'Unova Connect',
    it: 'Unova Connect',
    es: 'Unova Connect',
    ja: 'イッシュ連携',
  },
  'pf.tab.team': {
    en: 'Team & Coverage',
    fr: 'Équipe & Types',
    it: 'Squadra & Tipi',
    es: 'Equipo y Tipos',
    ja: '手持ち・相性',
  },
  'pf.tab.boxes': {
    en: 'PC Boxes (40)',
    fr: 'Boîtes PC (40)',
    it: 'Box PC (40)',
    es: 'Cajas PC (40)',
    ja: 'PCボックス (40)',
  },
  'pf.tab.calc': {
    en: 'Damage Calc & AI',
    fr: 'Calc & IA Gen 5',
    it: 'Calc & IA Gen 5',
    es: 'Calc e IA Gen 5',
    ja: 'ダメ計・Gen5 AI',
  },
  'pf.tab.shiny': { en: 'Shiny Hunt', fr: 'Chasse Shiny', it: 'Caccia Shiny', es: 'Caza Shiny', ja: '色違い厳選' },
  'pf.tab.tools': { en: 'Companion Tools', fr: 'Outils Compagnon', it: 'Strumenti', es: 'Herramientas', ja: 'ツール' },

  'pf.badges': {
    en: 'Gym Badges (16)',
    fr: 'Badges d’Arène (16)',
    it: 'Medaglie (16)',
    es: 'Medallas (16)',
    ja: 'ジムバッジ (16)',
  },
  'pf.nationalDex': { en: 'National Dex', fr: 'Dex national', it: 'Dex nazionale', es: 'Dex nacional', ja: '全国図鑑' },
  'pf.livingDex': { en: 'Living Dex', fr: 'Dex vivant', it: 'Living Dex', es: 'Living Dex', ja: 'リビング図鑑' },
  'pf.partyAndPC': { en: 'Party + PC', fr: 'Équipe + PC', it: 'Squadra + PC', es: 'Equipo + PC', ja: '手持ち+PC' },
  'pf.gymBadges': { en: 'Gym badges', fr: 'Badges d’Arène', it: 'Medaglie', es: 'Medallas', ja: 'ジムバッジ' },
  'pf.dexByGen': {
    en: 'National Pokédex by Generation',
    fr: 'Pokédex National par Génération',
    it: 'Pokédex Nazionale per Generazione',
    es: 'Pokédex Nacional por Generación',
    ja: '世代別全国図鑑',
  },
  'pf.specialForms': {
    en: 'Special & Battle Forms Checklist',
    fr: 'Formes spéciales & combat',
    it: 'Forme speciali e lotta',
    es: 'Formas especiales y combate',
    ja: '特殊・バトルフォルム',
  },
  'pf.cardPng': { en: 'Card PNG', fr: 'Carte PNG', it: 'Scheda PNG', es: 'Tarjeta PNG', ja: 'カードPNG' },
  'pf.favShinies': {
    en: 'Favorite Shinies (up to 12)',
    fr: 'Shinys favoris (12 max)',
    it: 'Shiny preferiti (max 12)',
    es: 'Shinys favoritos (máx 12)',
    ja: 'お気に入り色違い (最大12)',
  },
  'pf.resetTabs': {
    en: 'Reset Tab Order',
    fr: 'Réinitialiser l’ordre',
    it: 'Ripristina ordine',
    es: 'Restablecer orden',
    ja: 'タブ順をリセット',
  },

  'map.short': { en: 'Map', fr: 'Carte', it: 'Mappa', es: 'Mapa', ja: '地図' },
  'map.grotto': {
    en: 'Show Hidden Grotto #{id} on the map',
    fr: 'Afficher la Trouée Cachée nº {id} sur la carte',
    it: 'Mostra la Grotta Nascosta n. {id} sulla mappa',
    es: 'Mostrar el Claro Oculto n.º {id} en el mapa',
    ja: '隠し穴 #{id} を地図で見る',
  },
  'map.title': {
    en: 'Unova & Johto Interactive World Map',
    fr: 'Carte interactive Unys & Johto',
    it: 'Mappa interattiva Unima & Johto',
    es: 'Mapa interactivo Teselia y Johto',
    ja: 'イッシュ・ジョウト インタラクティブマップ',
  },
  'map.titleShort': { en: 'World Map', fr: 'Carte', it: 'Mappa', es: 'Mapa', ja: 'マップ' },
  'map.search': {
    en: 'Filter zone or TM…',
    fr: 'Filtrer une zone ou CT…',
    it: 'Filtra zona o MT…',
    es: 'Filtrar zona o MT…',
    ja: 'エリアや技マシンを絞り込む…',
  },
  'map.explore': {
    en: 'Explore Area',
    fr: 'Explorer la zone',
    it: 'Esplora area',
    es: 'Explorar zona',
    ja: 'エリア探索',
  },
  'map.jumpGuide': {
    en: 'Jump to Walkthrough',
    fr: 'Aller au guide',
    it: 'Vai alla guida',
    es: 'Ir a la guía',
    ja: '攻略へ移動',
  },
  'map.jumpGuideShort': { en: 'Walkthrough', fr: 'Guide', it: 'Guida', es: 'Guía', ja: '攻略' },
  'map.wild': { en: 'Encounters', fr: 'Rencontres', it: 'Incontri', es: 'Encuentros', ja: '出現ポケモン' },
  'map.wildShort': { en: 'Encounters', fr: 'Rencontres', it: 'Incontri', es: 'Encuentros', ja: '出現' },
  'map.trainers': { en: 'Trainers', fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
  'map.trainersShort': { en: 'Trainers', fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
  'map.items': {
    en: 'Items & TMs',
    fr: 'Objets & CT',
    it: 'Strumenti e MT',
    es: 'Objetos y MT',
    ja: 'どうぐ・技マシン',
  },
  'map.itemsShort': { en: 'Items', fr: 'Objets', it: 'Strumenti', es: 'Objetos', ja: 'どうぐ' },
  'map.done': { en: 'Done', fr: 'Fait', it: 'Fatto', es: 'Hecho', ja: '完了' },

  'calc.aiTitle': {
    en: 'Gen 5 Post-KO Switch-In AI Predictor',
    fr: 'IA de Switch Gen 5 après K.O.',
    it: 'Previsione Switch IA Gen 5',
    es: 'IA de Cambio Gen 5 tras K.O.',
    ja: '第5世代 死に出しAI予測',
  },
  'calc.sendToCalc': {
    en: 'Send to Calc',
    fr: 'Envoyer au Calc',
    it: 'Invia al Calc',
    es: 'Enviar al Calc',
    ja: 'ダメ計へ送る',
  },

  'ld.title': {
    en: 'Organize Living Dex (.sav Export)',
    fr: 'Organiser le Living Dex (Export .sav)',
    it: 'Organizza Living Dex (Esporta .sav)',
    es: 'Organizar Living Dex (Exportar .sav)',
    ja: 'リビング図鑑自動整理 (.sav書き出し)',
  },
  'ld.analyze': {
    en: 'Analyze & Preview Sort',
    fr: 'Analyser & prévisualiser',
    it: 'Analizza e anteprima',
    es: 'Analizar y previsualizar',
    ja: '解析してプレビュー',
  },
  'ld.export': {
    en: 'Download Sorted Save',
    fr: 'Télécharger la sauvegarde triée',
    it: 'Scarica salvataggio ordinato',
    es: 'Descargar partida ordenada',
    ja: '整理済みセーブを保存',
  },
  'ld.backup': {
    en: 'Download Original Backup',
    fr: 'Copie de l’originale',
    it: 'Backup originale',
    es: 'Copia del original',
    ja: '元データのバックアップ',
  },

  'sh.gamepad': {
    en: 'Controller Button',
    fr: 'Bouton manette',
    it: 'Tasto controller',
    es: 'Botón mando',
    ja: 'コントローラー',
  },
  'sh.hotkey': {
    en: 'Keyboard Hotkey',
    fr: 'Touche clavier',
    it: 'Tasto tastiera',
    es: 'Tecla rápida',
    ja: 'ショートカットキー',
  },
  'sh.pausedHunts': {
    en: 'Paused Hunts (Resume Anytime)',
    fr: 'Chasses en pause',
    it: 'Cacce in pausa',
    es: 'Cazas en pausa',
    ja: '一時停止中の厳選',
  },
  'sh.pip': {
    en: 'Always-on-Top PiP',
    fr: 'Fenêtre flottante PiP',
    it: 'Finestra PiP',
    es: 'Ventana PiP',
    ja: '最前面PiPウィンドウ',
  },

  'ref.tutors': {
    en: 'Move Tutors Directory (69 Moves)',
    fr: 'Maîtres des Capacités (69)',
    it: 'Insegnamosse (69)',
    es: 'Tutores de Movimientos (69)',
    ja: '教え技一覧 (69)',
  },
  'ref.facilities': {
    en: 'Battle Facilities Roster Browser',
    fr: 'Lieux de Combat & Équipes',
    it: 'Strutture Lotta & Squadre',
    es: 'Instalaciones de Combate',
    ja: 'バトル施設・トレーナー一覧',
  },

  'footer.title': {
    en: 'Strategy Guide & National Pokédex',
    fr: 'Guide Stratégique & Pokédex National',
    it: 'Guida Strategica & Pokédex Nazionale',
    es: 'Guía Estratégica y Pokédex Nacional',
    ja: '完全攻略ガイド & 全国図鑑',
  },
  'footer.desc': {
    en: 'Complete Unova & Johto walkthrough, interactive 3D route atlas, 1,372-entry National Pokédex, and 3DS LiveSync companion compiled directly from live ROM data.',
    fr: 'Aventure complète d’Unys & Johto, atlas 3D interactif, Pokédex National de 1 372 entrées et compagnon 3DS LiveSync compilés directement depuis la ROM.',
    it: 'Guida completa di Unima e Johto, atlante 3D interattivo, Pokédex Nazionale da 1.372 voci e companion 3DS LiveSync compilati direttamente dalla ROM.',
    es: 'Guía completa de Teselia y Johto, atlas 3D interactivo, Pokédex Nacional de 1.372 entradas y asistente 3DS LiveSync compilados directamente desde la ROM.',
    ja: 'イッシュ＆ジョウト完全攻略、3Dマップアトラス、全1,372種の全国図鑑、3DS LiveSyncコンパニオンをROMデータから直接生成。',
  },
  'footer.explore': { en: 'Explore', fr: 'Explorer', it: 'Esplora', es: 'Explorar', ja: 'ガイド' },
  'footer.companion': { en: 'Companion', fr: 'Compagnon', it: 'Companion', es: 'Herramientas', ja: 'ツール' },
  'footer.chipRegions': {
    en: 'Unova + Johto',
    fr: 'Unys + Johto',
    it: 'Unima + Johto',
    es: 'Teselia + Johto',
    ja: 'イッシュ + ジョウト',
  },
  'footer.chipDex': {
    en: '1,372 Pokédex',
    fr: 'Pokédex 1 372',
    it: 'Pokédex 1.372',
    es: 'Pokédex 1.372',
    ja: '図鑑 1,372種',
  },
  'footer.chipPwa': {
    en: 'Offline PWA',
    fr: 'PWA Hors ligne',
    it: 'PWA Offline',
    es: 'PWA sin conexión',
    ja: 'オフラインPWA',
  },
  'footer.colophon': {
    en: '100% original prose · Verified in-game DS sprites, maps & rosters',
    fr: 'Textes 100 % originaux · Sprites, cartes et équipes DS vérifiés',
    it: 'Testi 100% originali · Sprite, mappe e squadre DS verificati',
    es: 'Textos 100% originales · Sprites, mapas y equipos DS verificados',
    ja: '完全オリジナル解説・実機ROM準拠スプライト・マップ・トレーナーデータ',
  },
  'footer.disclaimer': {
    en: 'Unofficial, non-commercial fan project  -  not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc. All trademarks belong to their respective owners.',
    fr: 'Projet fan non officiel et non commercial  -  non affilié, approuvé ou sponsorisé par Pokémon, Nintendo, Game Freak ou Creatures Inc. Toutes les marques appartiennent à leurs propriétaires respectifs.',
    it: 'Progetto fan non ufficiale e non commerciale  -  non affiliato, approvato o sponsorizzato da Pokémon, Nintendo, Game Freak o Creatures Inc. Tutti i marchi appartengono ai rispettivi proprietari.',
    es: 'Proyecto fan no oficial y sin fines de lucro  -  no afiliado, respaldado ni patrocinado por Pokémon, Nintendo, Game Freak ni Creatures Inc. Todas las marcas pertenecen a sus respectivos propietarios.',
    ja: '非公式・非営利のファンプロジェクトです。Pokémon・任天堂・ゲームフリーク・クリーチャーズとは一切関係ありません。各商標はそれぞれの権利者に帰属します。',
  },
  'credits.kicker': {
    en: 'Boundless Black 2 Vol. II · Open Attribution',
    fr: 'Boundless Black 2 Vol. II · Attributions',
    it: 'Boundless Black 2 Vol. II · Attribuzioni',
    es: 'Boundless Black 2 Vol. II · Atribuciones',
    ja: 'Boundless Black 2 Vol. II・クレジット',
  },
  'credits.title': {
    en: 'Credits, Patch Sources & Attributions',
    fr: 'Crédits, Sources des Patchs & Attributions',
    it: 'Crediti, Fonti delle Patch e Attribuzioni',
    es: 'Créditos, Fuentes de Parches y Atribuciones',
    ja: 'クレジット・パッチ出典・謝辞',
  },
  'features.kicker': {
    en: 'Boundless Black 2 Vol. II · What’s Included',
    fr: 'Boundless Black 2 Vol. II · Contenu',
    it: 'Boundless Black 2 Vol. II · Cosa include',
    es: 'Boundless Black 2 Vol. II · Qué incluye',
    ja: 'Boundless Black 2 Vol. II・収録内容',
  },
  'features.title': {
    en: 'Vol. I, Vol. II & New 3DS Features',
    fr: 'Fonctionnalités Vol. I, Vol. II & New 3DS',
    it: 'Funzioni Vol. I, Vol. II e New 3DS',
    es: 'Funciones Vol. I, Vol. II y New 3DS',
    ja: 'Vol. I・Vol. II・New 3DS の機能',
  },
};

function readSavedLang(): GuideLang {
  try {
    if (typeof localStorage !== 'undefined') {
      const saved = localStorage.getItem(LANG_KEY) as GuideLang | null;

      if (saved && SUPPORTED_LANGS.some((l) => l.code === saved)) {
        return saved;
      }
    }
  } catch {
    /* ignore storage error */
  }

  return 'en';
}

let currentLang: GuideLang = readSavedLang();
const listeners = new Set<(lang: GuideLang) => void>();

export function initLang(): GuideLang {
  const saved = readSavedLang();
  if (saved !== currentLang) {
    currentLang = saved;
    for (const listener of listeners) {
      listener(currentLang);
    }
  }

  if (typeof document !== 'undefined') {
    document.documentElement.lang = currentLang;
  }

  applyDomI18n();

  if (currentLang !== 'en') {
    applyFullGuideTranslation(currentLang);
  }

  return currentLang;
}

// Svelte shares one listener across all mounted readers and releases it on teardown.
const trackLanguage = createSubscriber((update) => {
  const stopLang = onLangChange(update);
  const stopData = onTranslationDataChange(update);

  return () => {
    stopLang();
    stopData();
  };
});

export function getLang(): GuideLang {
  trackLanguage();
  return currentLang;
}

export function setLang(lang: GuideLang): void {
  if (!SUPPORTED_LANGS.some((l) => l.code === lang)) {
    return;
  }

  currentLang = lang;

  try {
    localStorage.setItem(LANG_KEY, lang);
  } catch {
    /* ignore storage error */
  }

  if (typeof document !== 'undefined') {
    document.documentElement.lang = lang;
    applyDomI18n();
    applyFullGuideTranslation(lang);
  }

  for (const fn of listeners) {
    fn(lang);
  }
}

export function onLangChange(fn: (lang: GuideLang) => void): () => void {
  listeners.add(fn);

  return () => listeners.delete(fn);
}

export function t(key: string, fallback?: string): string {
  const row = DICT[key];

  if (!row) {
    return fallback ?? key;
  }

  return row[getLang()] || row.en || fallback || key;
}

export function applyDomI18n(): void {
  if (typeof document === 'undefined') {
    return;
  }

  document.querySelectorAll<HTMLElement>('[data-i18n]').forEach((el) => {
    const key = el.dataset['i18n'];

    if (key) {
      const val = t(key, el.textContent || '');

      if (val) {
        el.textContent = val;
      }
    }
  });

  // Also sync key topbar & profile labels by ID if present
  const mapPairs: Array<[string, string]> = [
    ['tb-patch-btn .qx-lbl', 'nav.patcher'],
    ['tb-prof-btn .tb-ref-long', 'nav.profile'],
    ['tb-search-btn .tb-search-wide', 'nav.searchWide'],
    ['tb-search-btn .tb-search-txt', 'nav.searchHint'],
    ['tb-search-btn .tb-search-short', 'nav.search'],
  ];

  for (const [sel, key] of mapPairs) {
    const el = document.querySelector<HTMLElement>(`#${sel}`);

    if (el) {
      el.textContent = t(key, el.textContent || '');
    }
  }
}
