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

export const SUPPORTED_LANGS: ReadonlyArray<{
  code: GuideLang;
  label: string;
}> = [
  { code: 'en', label: 'EN' },
  { code: 'fr', label: 'FR' },
  { code: 'it', label: 'IT' },
  { code: 'es', label: 'ES' },
  { code: 'ja', label: '日本語' },
];

export const DICT: Record<string, Record<GuideLang, string>> = {
  'sh.clearBinding': {
    en: 'Clear binding',
    fr: 'Effacer le raccourci',
    it: 'Rimuovi assegnazione',
    es: 'Borrar asignación',
    ja: '割り当てを解除',
  },
  'sh.dropHunt': {
    en: 'Remove paused hunt',
    fr: 'Supprimer la chasse en pause',
    it: 'Rimuovi la ricerca in pausa',
    es: 'Eliminar búsqueda en pausa',
    ja: '中断した探索を削除',
  },
  storyPin: {
    en: 'Pin',
    fr: 'Épingler',
    it: 'Fissa',
    es: 'Fijar',
    ja: 'ピン留め',
  },
  storyUnpin: {
    en: 'Unpin',
    fr: 'Détacher',
    it: 'Rimuovi dai preferiti',
    es: 'Desfijar',
    ja: 'ピン留めを解除',
  },
  storyList: {
    en: 'Adventure Guide',
    fr: 'Guide d’aventure',
    it: 'Guida all’avventura',
    es: 'Guía de aventura',
    ja: '冒険ガイド',
  },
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
    en: 'Unsupported save size. Expected 1 MiB (Vol. 2) or 2 MiB (Vol. 3) Boundless .sav/.srm, or DeSmuME .dsv.',
    fr: 'Taille non prise en charge. Utilisez une sauvegarde Boundless de 1 Mio (Vol. 2) ou 2 Mio (Vol. 3) au format .sav/.srm, ou DeSmuME .dsv.',
    it: 'Dimensione non supportata. Usa un salvataggio Boundless da 1 MiB (Vol. 2) o 2 MiB (Vol. 3) in formato .sav/.srm, o DeSmuME .dsv.',
    es: 'Tamaño no admitido. Usa un guardado Boundless de 1 MiB (Vol. 2) o 2 MiB (Vol. 3) en formato .sav/.srm, o DeSmuME .dsv.',
    ja: 'サイズが違います。1 MiB (Vol. 2) または 2 MiB (Vol. 3) の Boundless .sav/.srm または DeSmuME .dsv を選んでください。',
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
  'nav.walkthrough': {
    en: 'Walkthrough',
    fr: 'Aventure',
    it: 'Guida',
    es: 'Guía',
    ja: '攻略',
  },
  'nav.reference': {
    en: 'Reference',
    fr: 'Référence',
    it: 'Riferimento',
    es: 'Referencia',
    ja: 'データ',
  },
  'nav.pokedex': {
    en: 'Pokédex',
    fr: 'Pokédex',
    it: 'Pokédex',
    es: 'Pokédex',
    ja: '図鑑',
  },
  'nav.profile': {
    en: 'Profile',
    fr: 'Profil',
    it: 'Profilo',
    es: 'Perfil',
    ja: 'プロフィール',
  },
  'nav.patcher': {
    en: '3DS Patcher',
    fr: 'Patcheur 3DS',
    it: 'Patcher 3DS',
    es: 'Parcheador 3DS',
    ja: '3DSパッチ',
  },
  'nav.methodology': {
    en: 'Methodology',
    fr: 'Méthodologie',
    it: 'Metodologia',
    es: 'Metodología',
    ja: '設計方針',
  },
  'nav.credits': {
    en: 'Credits & Sources',
    fr: 'Crédits & Sources',
    it: 'Crediti e Fonti',
    es: 'Créditos y Fuentes',
    ja: 'クレジット・出典',
  },
  'nav.features': {
    en: 'Features',
    fr: 'Fonctionnalités',
    it: 'Funzioni',
    es: 'Funciones',
    ja: '機能一覧',
  },
  'nav.vol3': {
    en: 'Vol. 3 Trilogy',
    fr: 'Trilogie Vol. 3',
    it: 'Trilogia Vol. 3',
    es: 'Trilogía Vol. 3',
    ja: 'Vol. 3 三部作',
  },
  'nav.vol3Short': {
    en: 'Vol. 3',
    fr: 'Vol. 3',
    it: 'Vol. 3',
    es: 'Vol. 3',
    ja: 'Vol. 3',
  },
  'nav.vol3Title': {
    en: 'Vol. 3 Trilogy (Act 1 + Act 2 + Johto, New 3DS Exclusive)',
    fr: 'Trilogie Vol. 3 (Acte 1 + Acte 2 + Johto, exclusivité New 3DS)',
    it: 'Trilogia Vol. 3 (Atto 1 + Atto 2 + Johto, esclusiva New 3DS)',
    es: 'Trilogía Vol. 3 (Acto 1 + Acto 2 + Johto, exclusivo de New 3DS)',
    ja: 'Vol. 3 三部作 (第1幕 + 第2幕 + ジョウト・New 3DS 専用)',
  },
  'nav.vol2': {
    en: 'Vol. 2 Redux',
    fr: 'Vol. 2 Redux',
    it: 'Vol. 2 Redux',
    es: 'Vol. 2 Redux',
    ja: 'Vol. 2 Redux',
  },
  'nav.vol2Short': {
    en: 'Vol. 2',
    fr: 'Vol. 2',
    it: 'Vol. 2',
    es: 'Vol. 2',
    ja: 'Vol. 2',
  },
  'nav.vol2Title': {
    en: 'Vol. 2 Unova & Johto Walkthrough',
    fr: 'Guide complet Vol. 2 Unys & Johto',
    it: 'Guida completa Vol. 2 Unima & Johto',
    es: 'Guía completa Vol. 2 Teselia & Johto',
    ja: 'Vol. 2 イッシュ＆ジョウト攻略ガイド',
  },
  'nav.edition': {
    en: 'Guide Edition',
    fr: 'Édition du guide',
    it: 'Edizione guida',
    es: 'Edición de la guía',
    ja: 'ガイド版切替',
  },
  'nav.tutors': {
    en: 'Tutors',
    fr: 'Maîtres',
    it: 'Insegnam.',
    es: 'Tutores',
    ja: '教え技',
  },
  'nav.facilities': {
    en: 'Facilities',
    fr: 'Lieux',
    it: 'Strutture',
    es: 'Instalac.',
    ja: '施設',
  },
  'nav.worldMap': {
    en: 'World Map',
    fr: 'Carte',
    it: 'Mappa',
    es: 'Mapa',
    ja: 'マップ',
  },
  'nav.team': {
    en: 'Team',
    fr: 'Équipe',
    it: 'Squadra',
    es: 'Equipo',
    ja: '手持ち',
  },
  'nav.more': { en: 'More', fr: 'Plus', it: 'Altro', es: 'Más', ja: 'その他' },
  'nav.theme': {
    en: 'Theme',
    fr: 'Thème',
    it: 'Tema',
    es: 'Tema',
    ja: 'テーマ',
  },
  'nav.language': {
    en: 'Language',
    fr: 'Langue',
    it: 'Lingua',
    es: 'Idioma',
    ja: '言語',
  },
  'nav.auto': { en: 'Auto', fr: 'Auto', it: 'Auto', es: 'Auto', ja: '自動' },
  'nav.light': {
    en: 'Light',
    fr: 'Clair',
    it: 'Chiaro',
    es: 'Claro',
    ja: 'ライト',
  },
  'nav.dark': {
    en: 'Dark',
    fr: 'Sombre',
    it: 'Scuro',
    es: 'Oscuro',
    ja: 'ダーク',
  },
  'nav.search': {
    en: 'Search',
    fr: 'Rechercher',
    it: 'Cerca',
    es: 'Buscar',
    ja: '検索',
  },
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
  'nav.tracker': {
    en: 'Tracker',
    fr: 'Suivi',
    it: 'Progressi',
    es: 'Progreso',
    ja: '進捗',
  },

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
  'search.cat.all': {
    en: 'All',
    fr: 'Tout',
    it: 'Tutto',
    es: 'Todo',
    ja: 'すべて',
  },
  'search.cat.pokemon': {
    en: 'Pokémon',
    fr: 'Pokémon',
    it: 'Pokémon',
    es: 'Pokémon',
    ja: 'ポケモン',
  },
  'search.cat.move': {
    en: 'Moves',
    fr: 'Capacités',
    it: 'Mosse',
    es: 'Movimientos',
    ja: '技',
  },
  'search.cat.item': {
    en: 'Items',
    fr: 'Objets',
    it: 'Strumenti',
    es: 'Objetos',
    ja: 'どうぐ',
  },
  'search.cat.ability': {
    en: 'Abilities',
    fr: 'Talents',
    it: 'Abilità',
    es: 'Habilidades',
    ja: '特性',
  },
  'search.cat.trainer': {
    en: 'Trainers',
    fr: 'Dresseurs',
    it: 'Allenatori',
    es: 'Entrenadores',
    ja: 'トレーナー',
  },
  'search.cat.location': {
    en: 'Locations',
    fr: 'Lieux',
    it: 'Luoghi',
    es: 'Lugares',
    ja: '場所',
  },
  'search.cat.section': {
    en: 'Guide',
    fr: 'Guide',
    it: 'Guida',
    es: 'Guía',
    ja: 'ガイド',
  },
  'search.recent': {
    en: 'Recent',
    fr: 'Récents',
    it: 'Recenti',
    es: 'Recientes',
    ja: '最近の履歴',
  },
  'search.quickJumps': {
    en: 'Quick Jumps',
    fr: 'Accès rapide',
    it: 'Accesso rapido',
    es: 'Accesos rápidos',
    ja: 'クイックジャンプ',
  },
  'search.clear': {
    en: 'Clear',
    fr: 'Effacer',
    it: 'Pulisci',
    es: 'Limpiar',
    ja: '消去',
  },
  'search.cancel': {
    en: 'Cancel',
    fr: 'Annuler',
    it: 'Chiudi',
    es: 'Cerrar',
    ja: '閉じる',
  },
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
  'pf.tab.shiny': {
    en: 'Shiny Hunt',
    fr: 'Chasse Shiny',
    it: 'Caccia Shiny',
    es: 'Caza Shiny',
    ja: '色違い厳選',
  },
  'pf.tab.tools': {
    en: 'Companion Tools',
    fr: 'Outils Compagnon',
    it: 'Strumenti',
    es: 'Herramientas',
    ja: 'ツール',
  },

  'pf.badges': {
    en: 'Gym Badges (16)',
    fr: 'Badges d’Arène (16)',
    it: 'Medaglie (16)',
    es: 'Medallas (16)',
    ja: 'ジムバッジ (16)',
  },
  'pf.nationalDex': {
    en: 'National Dex',
    fr: 'Dex national',
    it: 'Dex nazionale',
    es: 'Dex nacional',
    ja: '全国図鑑',
  },
  'pf.livingDex': {
    en: 'Living Dex',
    fr: 'Dex vivant',
    it: 'Living Dex',
    es: 'Living Dex',
    ja: 'リビング図鑑',
  },
  'pf.partyAndPC': {
    en: 'Party + PC',
    fr: 'Équipe + PC',
    it: 'Squadra + PC',
    es: 'Equipo + PC',
    ja: '手持ち+PC',
  },
  'pf.gymBadges': {
    en: 'Gym badges',
    fr: 'Badges d’Arène',
    it: 'Medaglie',
    es: 'Medallas',
    ja: 'ジムバッジ',
  },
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
  'pf.cardPng': {
    en: 'Card PNG',
    fr: 'Carte PNG',
    it: 'Scheda PNG',
    es: 'Tarjeta PNG',
    ja: 'カードPNG',
  },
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
  'map.titleShort': {
    en: 'World Map',
    fr: 'Carte',
    it: 'Mappa',
    es: 'Mapa',
    ja: 'マップ',
  },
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
  'map.firstWalkthrough': {
    en: 'Act 1 · Walkthrough',
    fr: 'Acte 1 · Guide',
    it: 'Atto 1 · Guida',
    es: 'Acto 1 · Guía',
    ja: '第1幕 · 攻略',
  },
  'map.jumpGuideShort': {
    en: 'Walkthrough',
    fr: 'Guide',
    it: 'Guida',
    es: 'Guía',
    ja: '攻略',
  },
  'map.wild': {
    en: 'Encounters',
    fr: 'Rencontres',
    it: 'Incontri',
    es: 'Encuentros',
    ja: '出現ポケモン',
  },
  'map.wildShort': {
    en: 'Encounters',
    fr: 'Rencontres',
    it: 'Incontri',
    es: 'Encuentros',
    ja: '出現',
  },
  'map.trainers': {
    en: 'Trainers',
    fr: 'Dresseurs',
    it: 'Allenatori',
    es: 'Entrenadores',
    ja: 'トレーナー',
  },
  'map.trainersShort': {
    en: 'Trainers',
    fr: 'Dresseurs',
    it: 'Allenatori',
    es: 'Entrenadores',
    ja: 'トレーナー',
  },
  'map.items': {
    en: 'Items & TMs',
    fr: 'Objets & CT',
    it: 'Strumenti e MT',
    es: 'Objetos y MT',
    ja: 'どうぐ・技マシン',
  },
  'map.itemsShort': {
    en: 'Items',
    fr: 'Objets',
    it: 'Strumenti',
    es: 'Objetos',
    ja: 'どうぐ',
  },
  'map.done': { en: 'Done', fr: 'Fait', it: 'Fatto', es: 'Hecho', ja: '完了' },

  'calc.switchEstimate': {
    en: 'Switch estimate',
    fr: 'Relève probable',
    it: 'Cambio previsto',
    es: 'Cambio probable',
    ja: '交代予測',
  },
  'calc.loadBoss': {
    en: 'Load Boss…',
    fr: 'Adversaire…',
    it: 'Avversario…',
    es: 'Rival…',
    ja: '相手を選ぶ…',
  },
  'calc.emptyTeam': {
    en: 'Load a trainer or a Battle Facility team to see which Pokémon might enter after a KO.',
    fr: 'Choisissez un Dresseur ou une équipe de combat pour voir quel Pokémon pourrait entrer après un K.O.',
    it: 'Seleziona un Allenatore o una squadra di una struttura lotta per scoprire quale Pokémon potrebbe entrare dopo un KO.',
    es: 'Elige un Entrenador o un equipo de una instalación de combate para ver qué Pokémon podría salir tras un KO.',
    ja: 'トレーナーかバトル施設のチームを選ぶと、相手のポケモンが倒れた後に次に出てくるポケモンを予測できます。',
  },
  'calc.switchRanking': {
    en: 'remaining · Ranked by move power and type matchups',
    fr: 'en état de combattre · Classement selon la puissance des capacités et les affinités de types',
    it: 'in grado di lottare · Ordine basato sulla potenza delle mosse e sui tipi',
    es: 'en combate · Orden según la potencia de los movimientos y los tipos',
    ja: '匹が戦闘可能 · 技の威力とタイプ相性による予測順',
  },
  'calc.resetKOs': {
    en: 'Reset KOs',
    fr: 'Annuler les K.O.',
    it: 'Azzera KO',
    es: 'Restablecer KO',
    ja: 'ひんしをリセット',
  },
  'calc.target': {
    en: 'Target',
    fr: 'Cibler',
    it: 'Scegli',
    es: 'Elegir',
    ja: '対象にする',
  },
  'calc.revive': {
    en: 'Revive',
    fr: 'Ranimer',
    it: 'Rianima',
    es: 'Revivir',
    ja: '復活',
  },
  'calc.ko': { en: 'KO', fr: 'K.O.', it: 'KO', es: 'KO', ja: 'ひんし' },
  'calc.active': {
    en: 'Active',
    fr: 'En jeu',
    it: 'In campo',
    es: 'En campo',
    ja: '場にいる',
  },
  'calc.next': {
    en: 'Next In',
    fr: 'Suivant',
    it: 'Prossimo',
    es: 'Siguiente',
    ja: '次の候補',
  },
  'calc.ai': { en: 'AI', fr: 'IA', it: 'IA', es: 'IA', ja: 'AI' },
  'calc.tie': {
    en: 'Tie',
    fr: 'Égalité',
    it: 'Parità',
    es: 'Empate',
    ja: '同速',
  },
  'calc.faster': {
    en: 'Faster',
    fr: 'Plus rapide',
    it: 'Più veloce',
    es: 'Más rápido',
    ja: '先手',
  },
  'calc.slower': {
    en: 'Slower',
    fr: 'Plus lent',
    it: 'Più lento',
    es: 'Más lento',
    ja: '後手',
  },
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
  'footer.explore': {
    en: 'Explore',
    fr: 'Explorer',
    it: 'Esplora',
    es: 'Explorar',
    ja: 'ガイド',
  },
  'footer.companion': {
    en: 'Companion',
    fr: 'Compagnon',
    it: 'Companion',
    es: 'Herramientas',
    ja: 'ツール',
  },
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
  'vol3.kicker': {
    en: 'New Nintendo 3DS Exclusive · 3-Act Trilogy · Act 1 + Act 2 + Johto',
    fr: 'Exclusivité New Nintendo 3DS · Trilogie en 3 actes · NB1 + NB2 + Johto',
    it: 'Esclusiva New Nintendo 3DS · Trilogia in 3 atti · NB1 + NB2 + Johto',
    es: 'Exclusivo de New Nintendo 3DS · Trilogía en 3 actos · BN1 + BN2 + Johto',
    ja: 'New ニンテンドー3DS専用・3幕構成・第1幕 + 第2幕 + ジョウト',
  },
  'vol3.title': {
    en: 'Boundless Vol. 3: Complete Unova & Johto Trilogy',
    fr: 'Boundless Vol. 3 : Trilogie complète Unys & Johto',
    it: 'Boundless Vol. 3: Trilogia completa Unima e Johto',
    es: 'Boundless Vol. 3: Trilogía completa Teselia y Johto',
    ja: 'Boundless Vol. 3: イッシュ＆ジョウト完全三部作',
  },
  'vol3.subtitle': {
    en: 'Start with Hilbert in Nuvema Town or Rosa in Aspertia City. If Rosa goes first, play through Hilbert’s memories after beating Iris. Finish both journeys to reach Johto.',
    fr: 'Partez avec Ludwig à Renouet ou Écho à Pavonnay. Si Écho commence, revivez les souvenirs de Ludwig après Iris. Terminez les deux aventures pour rejoindre Johto.',
    it: 'Inizia con Alcide a Soffiolieve o Rina ad Alisopoli. Se inizi con Rina, rivivi i ricordi di Alcide dopo Iris. Completa entrambe le avventure per raggiungere Johto.',
    es: 'Empieza con Lucho en Pueblo Arcilla o con Nanci en Ciudad Engobe. Si eliges a Nanci, revive los recuerdos de Lucho tras vencer a Iris. Completa las dos aventuras para llegar a Johto.',
    ja: 'トウヤとカノコタウンから、またはメイとヒオウギシティから出発。メイを先に選ぶと、アイリスに勝った後にトウヤの記憶をたどります。二人の旅を終えるとジョウトへ進めます。',
  },
  'vol3.tabOverview': {
    en: 'Trilogy Overview',
    fr: 'Vue d’ensemble',
    it: 'Panoramica',
    es: 'Resumen',
    ja: '三部作の概要',
  },
  'vol3.tabSuccession': {
    en: '2-Year Route Diffs',
    fr: 'Évolution sur 2 ans',
    it: 'Cambiamenti in 2 anni',
    es: 'Cambios en 2 años',
    ja: '2年後の生態変化',
  },
  'vol3.tabRoutes': {
    en: 'Act 1 Encounters',
    fr: 'Rencontres NB1',
    it: 'Incontri NB1',
    es: 'Encuentros BN1',
    ja: '第1幕 出現テーブル',
  },
  'vol3.tabBosses': {
    en: 'Act 1 Bosses & Statics',
    fr: 'Boss NB1 & Fixes',
    it: 'Boss NB1 e Statici',
    es: 'Jefes BN1 y Estáticos',
    ja: '第1幕 ボス・固定シンボル',
  },
  'vol3.tabJohto': {
    en: 'Act 3 Johto Reunion',
    fr: 'Acte 3 Johto',
    it: 'Atto 3 Johto',
    es: 'Acto 3 Johto',
    ja: '第III幕 ジョウト再集結',
  },
  'vol3.milestonesHeading': {
    en: 'Trilogy progress',
    fr: 'Progression de la trilogie',
    it: 'Progressi della trilogia',
    es: 'Progreso de la trilogía',
    ja: '三部作の進行',
  },
  'vol3.johtoRoutesHeading': {
    en: 'Wild Pokémon in Johto',
    fr: 'Pokémon sauvages de Johto',
    it: 'Pokémon selvatici a Johto',
    es: 'Pokémon salvajes de Johto',
    ja: 'ジョウト地方の野生のポケモン',
  },
  'vol3.reunionDescription': {
    en: 'Hilbert and Rosa meet after the battle with Iris. Once both journeys are complete, look in the PC for Hilbert’s Pokémon and in the Bag for his Mega Stones.',
    fr: 'Ludwig et Écho se rencontrent après le combat contre Iris. Une fois les deux aventures terminées, retrouvez les Pokémon de Ludwig dans le PC et ses Méga-Gemmes dans le Sac.',
    it: 'Alcide e Rina si incontrano dopo la lotta con Iris. Al termine delle due avventure, trovi i Pokémon di Alcide nel PC e le sue Megapietre nella Borsa.',
    es: 'Lucho y Nanci se encuentran tras el combate contra Iris. Cuando termines las dos aventuras, encontrarás los Pokémon de Lucho en el PC y sus Megapiedras en la Bolsa.',
    ja: 'アイリス戦の後、トウヤとメイが出会います。二人の旅が終わると、トウヤのポケモンはパソコンに、メガストーンはバッグに入ります。',
  },
  'vol3.johtoBossesHeading': {
    en: 'Trainer teams after the Vault Reunion',
    fr: 'Équipes des Dresseurs après la récupération du contenu du coffre',
    it: 'Squadre degli Allenatori dopo il recupero dei Pokémon dal deposito',
    es: 'Equipos de Entrenadores tras recuperar los Pokémon de la cámara',
    ja: '保管庫のポケモンとの再会後のトレーナーの手持ち',
  },
  'vol3.filterJohto': {
    en: 'Search Johto area or Pokémon…',
    fr: 'Chercher une zone de Johto ou un Pokémon…',
    it: 'Cerca area di Johto o Pokémon…',
    es: 'Buscar zona de Johto o Pokémon…',
    ja: 'ジョウトのエリアやポケモン名で検索…',
  },
  'vol3.levelLadder': {
    en: 'Level Cap Ladder',
    fr: 'Plafonds de niveau',
    it: 'Scala dei livelli',
    es: 'Límites de nivel',
    ja: 'レベルキャップ推移',
  },
  'vol3.megaHeading': {
    en: 'Act 1 Ancient Key Stone & Zero-Overlap Megas',
    fr: 'Gemme Sésame antique NB1 & Méga sans doublon',
    it: 'Pietrachiave antica NB1 e Mega senza duplicati',
    es: 'Piedra Activadora antigua BN1 y Megas sin solapamiento',
    ja: '第1幕 古代のキーストーン＆重複なしメガ枠',
  },
  'vol3.saveHeading': {
    en: 'Native 2 MiB Save & 100% Gen 1-9 Ecology (1,025/1,025)',
    fr: 'Sauvegarde native 2 Mio & Écologie 100% Gén 1-9 (1 025/1 025)',
    it: 'Salvataggio nativo 2 MiB ed Ecologia 100% Gen 1-9 (1,025/1,025)',
    es: 'Guardado nativo 2 MiB y Ecología 100% Gen 1-9 (1,025/1,025)',
    ja: 'ネイティブ2MiBセーブ＆第1〜9世代100%入手対応 (1,025/1,025)',
  },
  'vol3.wildStarters': {
    en: 'Act 1 Wild Starters (9)',
    fr: 'Starters sauvages de l’Acte 1 · 9',
    it: 'Starter selvatici Atto 1 · 9',
    es: 'Iniciales salvajes del Acto 1 · 9',
    ja: '第I幕(第1幕) 野生御三家 (9種)',
  },
  'vol3.successionDesc': {
    en: 'Revisit Unova two years later to see which Pokémon stayed, evolved or moved away, and which species arrived.',
    fr: 'Comparez les zones communes d’Unys après 2 ans. Environ 35% des espèces sont restées ou ont évolué, 30% ont quitté leur zone de NB1 et 35% sont arrivées dans NB2 en 2 ans.',
    it: 'Confronta le zone di Unima dopo 2 anni. Circa il 35% delle specie è rimasto o si è evoluto, il 30% ha lasciato le zone di NB1 e il 35% è arrivato in NB2 in 2 anni.',
    es: 'Compara las zonas de Teselia tras 2 años. Un 35% de las especies se quedó o evolucionó, un 30% dejó su zona de BN1 y un 35% llegó a BN2 en esos 2 años.',
    ja: '2年後のイッシュ地方を比較。定着または進化した種（約35%）、第1幕から移動した種（約30%）、2年間で第2幕に新たに現れた種（約35%）。',
  },
  'vol3.filterSuccession': {
    en: 'Filter route or species…',
    fr: 'Filtrer une route ou espèce…',
    it: 'Filtra percorso o specie…',
    es: 'Filtrar ruta o especie…',
    ja: 'ルートやポケモン名で検索…',
  },
  'vol3.filterRoutes': {
    en: 'Search Act 1 area or Pokémon…',
    fr: 'Chercher une zone NB1 ou un Pokémon…',
    it: 'Cerca area NB1 o Pokémon…',
    es: 'Buscar zona BN1 o Pokémon…',
    ja: '第1幕エリアやポケモン名で検索…',
  },
  'vol3.allSplits': {
    en: 'All Splits',
    fr: 'Tous les chapitres',
    it: 'Tutti gli split',
    es: 'Todos los tramos',
    ja: '全スプリット',
  },
  'vol3.anchorsLabel': {
    en: 'Familiar / Evolved Anchors',
    fr: 'Espèces familières / évoluées',
    it: 'Specie familiari / evolute',
    es: 'Especies familiares / evolucionadas',
    ja: '定着・進化アンカー',
  },
  'vol3.migratedLabel': {
    en: 'Migrated Out',
    fr: 'Espèces migrées',
    it: 'Specie migrate',
    es: 'Migraron fuera',
    ja: '移動・減少',
  },
  'vol3.newcomersLabel': {
    en: '2-Year Newcomers',
    fr: 'Nouveaux arrivants (2 ans)',
    it: 'Nuovi arrivi (2 anni)',
    es: 'Recién llegados (2 años)',
    ja: '2年後の新規種',
  },
  'vol3.bw1Lesson': {
    en: 'Act 1 Lesson',
    fr: 'Leçon NB1',
    it: 'Lezione NB1',
    es: 'Lección BN1',
    ja: '第1幕 攻略テーマ',
  },
  'vol3.bw2Contrast': {
    en: '2 Years Later (Act 2 Contrast)',
    fr: '2 ans plus tard (contraste NB2)',
    it: '2 anni dopo (contrasto NB2)',
    es: '2 años después (contraste BN2)',
    ja: '2年後 (第2幕との対比)',
  },
  'vol3.staticsHeading': {
    en: 'Cross-Era Static & Legendary Deduplication',
    fr: 'Déduplication des fixes & légendaires inter-ères',
    it: 'Deduplicazione statici e leggendari tra ere',
    es: 'Deduplicación de estáticos y legendarios entre eras',
    ja: '世代間 固定シンボル・伝説重複防止',
  },
  'vol3.staticsDesc': {
    en: 'You can catch each of these Pokémon once. If you miss one, look for it again two years later.',
    fr: 'Capturer un Pokémon fixe lié dans l’Acte 1 supprime automatiquement son doublon dans l’Acte 2 via le masque natif caught_statics (et inversement).',
    it: 'Catturare uno statico collegato nell’Atto 1 rimuove automaticamente il duplicato nell’Atto 2 tramite la bitmask nativa caught_statics (e viceversa).',
    es: 'Capturar cualquier estático enlazado en el Acto 1 suprime automáticamente su duplicado en el Acto 2 mediante la máscara nativa caught_statics (y viceversa).',
    ja: '第I幕で連動する固定シンボルを捕獲すると、ネイティブの caught_statics ビットマスクにより第II幕の重複個体が自動で非表示になります（逆も同様）。',
  },
  'vol3.bw1PostgameTag': {
    en: 'Act 1 Postgame (Cap 75)',
    fr: 'Post-jeu NB1 (Niv. 75)',
    it: 'Post-gioco NB1 (Cap 75)',
    es: 'Postjuego BN1 (Cap 75)',
    ja: '第1幕 殿堂入り後 (上限75)',
  },
  'vol3.bw1StoryBadgeTag': {
    en: 'Act 1 Story (Badge',
    fr: 'Histoire NB1 (Badge',
    it: 'Storia NB1 (Medaglia',
    es: 'Historia BN1 (Medalla',
    ja: '第1幕 本編 (バッジ',
  },
  'vol3.switchToVol2': {
    en: 'Switch to Vol. 2 Guide',
    fr: 'Passer au guide Vol. 2',
    it: 'Passa alla guida Vol. 2',
    es: 'Cambiar a la guía Vol. 2',
    ja: 'Vol. 2 攻略ガイドへ切替',
  },
  'edition.eyebrow': {
    en: 'Choose Your Edition · Vol. II or Vol. III',
    fr: 'Choisissez votre édition · Vol. II ou Vol. III',
    it: 'Scegli la tua edizione · Vol. II o Vol. III',
    es: 'Elige tu edición · Vol. II o Vol. III',
    ja: 'エディション選択 · Vol. II / Vol. III',
  },
  'edition.heading': {
    en: 'Choose Your Game Edition',
    fr: 'Choisissez votre édition du jeu',
    it: 'Scegli la tua edizione del gioco',
    es: 'Elige tu edición del juego',
    ja: 'プレイするエディションを選択',
  },
  'edition.sub': {
    en: 'Switch between Vol. II (Unova & Johto) and Vol. III (full Act 1 + Act 2 + Johto trilogy). The walkthrough, journey bar, route tables, bosses, and Pokédex update automatically.',
    fr: 'Basculez entre Vol. II (Unys & Johto) et Vol. III (trilogie complète Acte 1 + Acte 2 + Johto). Le guide, la barre de progression, les routes, les boss et le Pokédex s’adaptent automatiquement.',
    it: 'Passa tra Vol. II (Unima & Johto) e Vol. III (trilogia completa Atto 1 + Atto 2 + Johto). Guida, barra di avanzamento, percorsi, boss e Pokédex si aggiornano automaticamente.',
    es: 'Cambia entre Vol. II (Teselia & Johto) y Vol. III (trilogía completa Acto 1 + Acto 2 + Johto). La guía, la barra de progreso, las rutas, los jefes y la Pokédex se actualizan automáticamente.',
    ja: 'Vol. II（イッシュ＆ジョウト）と Vol. III（第1幕＋第2幕＋ジョウト完全三部作）を切り替えます。攻略チャート、進行バー、出現テーブル、ボス、図鑑が自動で切り替わります。',
  },
  'edition.syncNote': {
    en: 'Syncs with header switcher & save imports · Change anytime',
    fr: 'Synchronisé avec l’en-tête et les sauvegardes · Modifiable à tout moment',
    it: 'Sincronizzato con l’intestazione e i salvataggi · Modificabile sempre',
    es: 'Sincronizado con la barra superior y tus partidas · Cámbialo cuando quieras',
    ja: 'ヘッダー切替・セーブ読込と連動 · いつでも変更可能',
  },
  'edition.specCampaign': {
    en: 'Campaign',
    fr: 'Campagne',
    it: 'Campagna',
    es: 'Campaña',
    ja: 'ストーリー',
  },
  'edition.specPlatform': {
    en: 'Platforms',
    fr: 'Plateformes',
    it: 'Piattaforme',
    es: 'Plataformas',
    ja: '対応機種',
  },
  'edition.specSave': {
    en: 'Save & Dex',
    fr: 'Sauvegarde & Dex',
    it: 'Salvataggio & Dex',
    es: 'Partida y Dex',
    ja: 'セーブ＆図鑑',
  },
  'edition.bestFor': {
    en: 'Best for:',
    fr: 'Idéal pour :',
    it: 'Ideale per:',
    es: 'Ideal para:',
    ja: 'おすすめ：',
  },
  'edition.activeLabel': {
    en: 'Active Edition',
    fr: 'Édition active',
    it: 'Edizione attiva',
    es: 'Edición activa',
    ja: '選択中のエディション',
  },
  'edition.vol2Title': {
    en: 'Vol. II · Unova & Johto',
    fr: 'Vol. II · Unys & Johto',
    it: 'Vol. II · Unima & Johto',
    es: 'Vol. II · Teselia & Johto',
    ja: 'Vol. II · イッシュ＆ジョウト',
  },
  'edition.vol2Tag': {
    en: '16 Badges · NDS + 3DS',
    fr: '16 Badges · NDS + 3DS',
    it: '16 Medaglie · NDS + 3DS',
    es: '16 Medallas · NDS + 3DS',
    ja: 'バッジ16個 · NDS + 3DS',
  },
  'edition.vol2Pitch': {
    en: 'The complete Black 2 & Johto campaign from Aspertia City through Champion Iris, all 8 Johto Gyms, and Trainer Red on Mt. Silver.',
    fr: 'La campagne complète Noir 2 & Johto, de Pavonnay à Iris, les 8 Arènes de Johto et Red au Mont Argenté.',
    it: 'La campagna completa Nero 2 & Johto, da Alisopoli a Iris, tutte le 8 Palestre di Johto e Rosso sul Monte Argento.',
    es: 'La campaña completa Negro 2 y Johto, desde Ciudad Engobe hasta Iris, los 8 Gimnasios de Johto y Rojo en el Monte Plateado.',
    ja: 'ブラック2のヒオウギシティからチャンピオンのアイリス戦、ジョウトの8つのジム、シロガネやまのレッド戦までを攻略。',
  },
  'edition.vol2Campaign': {
    en: '13 Chapters · Aspertia City to Mt. Silver',
    fr: '13 chapitres · Pavonnay au Mont Argenté',
    it: '13 capitoli · Alisopoli al Monte Argento',
    es: '13 capítulos · Engobe al Monte Plateado',
    ja: '全13章 · ヒオウギシティからシロガネ山まで',
  },
  'edition.vol2Platform': {
    en: 'Nintendo DS, melonDS & Native New 3DS',
    fr: 'Nintendo DS, melonDS & New 3DS natif',
    it: 'Nintendo DS, melonDS & New 3DS nativo',
    es: 'Nintendo DS, melonDS y New 3DS nativo',
    ja: 'Nintendo DS・melonDS・New 3DS ネイティブ',
  },
  'edition.vol2Save': {
    en: '1 MiB Shared Save · 1,025 Gen 1-9',
    fr: 'Sauvegarde 1 Mio · 1 025 Gén 1-9',
    it: 'Salvataggio 1 MiB · 1,025 Gen 1-9',
    es: 'Partida 1 MiB · 1,025 Gen 1-9',
    ja: '1 MiB 共通セーブ · 全1,025種 (第1-9世代)',
  },
  'edition.vol2Who': {
    en: 'Playing on DS hardware, melonDS, or the standard Vol. II New 3DS CIA.',
    fr: 'Jouer sur DS, melonDS ou la version CIA New 3DS standard de Vol. II.',
    it: 'Giocare su DS, melonDS o sul CIA New 3DS standard di Vol. II.',
    es: 'Jugar en DS, melonDS o el CIA estándar de Vol. II para New 3DS.',
    ja: 'DS実機、melonDS、または通常の Vol. II New 3DS CIA で遊ぶ方に。',
  },
  'edition.selectVol2': {
    en: 'Select Vol. II',
    fr: 'Choisir Vol. II',
    it: 'Seleziona Vol. II',
    es: 'Elegir Vol. II',
    ja: 'Vol. II を選択',
  },
  'edition.vol3Title': {
    en: 'Vol. III · The Complete Trilogy',
    fr: 'Vol. III · La Trilogie Complète',
    it: 'Vol. III · La Trilogia Completa',
    es: 'Vol. III · La Trilogía Completa',
    ja: 'Vol. III · 完全三部作',
  },
  'edition.vol3Tag': {
    en: '24 Badges · New 3DS Exclusive',
    fr: '24 Badges · Exclusivité New 3DS',
    it: '24 Medaglie · Esclusiva New 3DS',
    es: '24 Medallas · Exclusivo New 3DS',
    ja: 'バッジ24個 · New 3DS 専用',
  },
  'edition.vol3Pitch': {
    en: 'Start with Hilbert in Nuvema Town or Rosa in Aspertia City. If Rosa goes first, play through Hilbert’s memories after beating Iris. Finish both journeys to reach Johto.',
    fr: 'Partez avec Ludwig à Renouet ou Écho à Pavonnay. Si Écho commence, revivez les souvenirs de Ludwig après Iris. Terminez les deux aventures pour rejoindre Johto.',
    it: 'Inizia con Alcide a Soffiolieve o Rina ad Alisopoli. Se inizi con Rina, rivivi i ricordi di Alcide dopo Iris. Completa entrambe le avventure per raggiungere Johto.',
    es: 'Empieza con Lucho en Pueblo Arcilla o con Nanci en Ciudad Engobe. Si eliges a Nanci, revive los recuerdos de Lucho tras vencer a Iris. Completa las dos aventuras para llegar a Johto.',
    ja: 'トウヤとカノコタウンから、またはメイとヒオウギシティから出発。メイを先に選ぶと、アイリスに勝った後にトウヤの記憶をたどります。二人の旅を終えるとジョウトへ進めます。',
  },
  'edition.vol3Campaign': {
    en: '21 Chapters · Two journeys through Unova and one through Johto',
    fr: '21 chapitres · Acte 1, Acte 2 & Acte 3 Johto',
    it: '21 capitoli · Atto 1, Atto 2 & Atto 3 Johto',
    es: '21 capítulos · Acto 1, Acto 2 y Acto 3 Johto',
    ja: '全21章 · 第I部 第1幕・第II部 第2幕・第III部 ジョウト',
  },
  'edition.vol3Platform': {
    en: 'Native New Nintendo 3DS & Azahar (Exclusive)',
    fr: 'New Nintendo 3DS natif & Azahar (exclusif)',
    it: 'New Nintendo 3DS nativo & Azahar (esclusiva)',
    es: 'New Nintendo 3DS nativo y Azahar (exclusivo)',
    ja: 'New ニンテンドー3DS ネイティブ / Azahar 専用',
  },
  'edition.vol3Save': {
    en: '2 MiB Native Vault Save · 1,025 Gen 1-9',
    fr: 'Sauvegarde 2 Mio Coffre PC · 1 025 Gén 1-9',
    it: 'Salvataggio 2 MiB Caveau PC · 1,025 Gen 1-9',
    es: 'Partida 2 MiB Bóveda PC · 1,025 Gen 1-9',
    ja: '2 MiB PC保管庫セーブ · 全1,025種 (第1-9世代)',
  },
  'edition.vol3Who': {
    en: 'Following both generations of Unova trainers through all 24 badges on New Nintendo 3DS.',
    fr: 'Jouer à les 3 actes de la trilogie Acte 1 + Acte 2 + Johto sur New 3DS avec 56 boss Acte 1 et 24 sanctuaires.',
    it: 'Giocare ai 3 atti della trilogia Atto 1 + Atto 2 + Johto su New 3DS con 56 boss Atto 1 e 24 santuari.',
    es: 'Jugar a los 3 actos de la trilogía Acto 1 + Acto 2 + Johto en New 3DS con 56 jefes Acto 1 y 24 santuarios.',
    ja: '第1幕＋第2幕＋ジョウト全3部作（第1幕ボス56編成・伝説の祠24箇所）をNew 3DSで遊ぶ方に。',
  },
  'edition.selectVol3': {
    en: 'Select Vol. III',
    fr: 'Choisir Vol. III',
    it: 'Seleziona Vol. III',
    es: 'Elegir Vol. III',
    ja: 'Vol. III を選択',
  },
  'vol3.editionVol2Sub': {
    en: 'Unova + Johto (13 Chapters)',
    fr: 'Unys NB2 + Johto (13 chapitres)',
    it: 'Unima BN2 + Johto (13 capitoli)',
    es: 'Teselia NB2 + Johto (13 capítulos)',
    ja: '第2幕 イッシュ＋ジョウト（全13章）',
  },
  'vol3.editionVol3Sub': {
    en: '3-Act Trilogy · Act 1 + Act 2 + Johto',
    fr: 'Trilogie en 3 actes · NB1 + NB2 + Johto',
    it: 'Trilogia in 3 atti · BN1 + BN2 + Johto',
    es: 'Trilogía en 3 actos · NB1 + NB2 + Johto',
    ja: '全3幕 · 第1幕＋第2幕＋ジョウト',
  },
  'vol3.starter.snivy': {
    en: 'Bianca takes Oshawott and Cheren takes Tepig. Pick up Panpour in the Dreamyard and save its Water attacks for Chili’s Pansear.',
    fr: 'Bianca choisit Moustillon et Tcheren prend Gruikui. Récupérez Flotajou aux Vestiges du Rêve et gardez ses attaques Eau pour le Flamajou d’Armando.',
    it: 'Belle sceglie Oshawott e Komor prende Tepig. Ritira Panpour al Cantiere dei Sogni e riserva le sue mosse Acqua al Pansear di Chicco.',
    es: 'Bel elige a Oshawott y Cheren a Tepig. Recoge a Panpour en el Solar de los Sueños y reserva sus ataques de Agua para el Pansear de Zeo.',
    ja: 'ベルはミジュマル、チェレンはポカブを選ぶ。夢の跡地でヒヤップをもらい、ポッドのバオップにみず技で挑もう。',
  },
  'vol3.starter.tepig': {
    en: 'Bianca takes Snivy and Cheren takes Oshawott. Pick up Pansage in the Dreamyard and save its Grass attacks for Cress’s Panpour.',
    fr: 'Bianca choisit Vipélierre et Tcheren prend Moustillon. Récupérez Feuillajou aux Vestiges du Rêve et gardez ses attaques Plante pour le Flotajou de Noa.',
    it: 'Belle sceglie Snivy e Komor prende Oshawott. Ritira Pansage al Cantiere dei Sogni e riserva le sue mosse Erba al Panpour di Maisello.',
    es: 'Bel elige a Snivy y Cheren a Oshawott. Recoge a Pansage en el Solar de los Sueños y reserva sus ataques de Planta para el Panpour de Maíz.',
    ja: 'ベルはツタージャ、チェレンはミジュマルを選ぶ。夢の跡地でヤナップをもらい、コーンのヒヤップにくさ技で挑もう。',
  },
  'vol3.starter.oshawott': {
    en: 'Bianca takes Tepig and Cheren takes Snivy. Pick up Pansear in the Dreamyard and save its Fire attacks for Cilan’s Pansage.',
    fr: 'Bianca choisit Gruikui et Tcheren prend Vipélierre. Récupérez Flamajou aux Vestiges du Rêve et gardez ses attaques Feu pour le Feuillajou de Rachid.',
    it: 'Belle sceglie Tepig e Komor prende Snivy. Ritira Pansear al Cantiere dei Sogni e riserva le sue mosse Fuoco al Pansage di Spighetto.',
    es: 'Bel elige a Tepig y Cheren a Snivy. Recoge a Pansear en el Solar de los Sueños y reserva sus ataques de Fuego para el Pansage de Millo.',
    ja: 'ベルはポカブ、チェレンはツタージャを選ぶ。夢の跡地でバオップをもらい、デントのヤナップにほのお技で挑もう。',
  },
  'vol3.coverKicker': {
    en: 'Act 1 · Act 2 · JOHTO · NEW 3DS EXCLUSIVE',
    fr: 'Acte 1 · Acte 2 · JOHTO · EXCLUSIVITÉ NEW 3DS',
    it: 'Atto 1 · Atto 2 · JOHTO · ESCLUSIVA NEW 3DS',
    es: 'Acto 1 · Acto 2 · JOHTO · EXCLUSIVO NEW 3DS',
    ja: '第1幕・第2幕・ジョウト · New 3DS 専用',
  },
  'vol3.coverSub': {
    en: 'Start with Hilbert in Nuvema Town or Rosa in Aspertia City. If Rosa goes first, play through Hilbert’s memories after beating Iris. Finish both journeys to reach Johto.',
    fr: 'Partez avec Ludwig à Renouet ou Écho à Pavonnay. Si Écho commence, revivez les souvenirs de Ludwig après Iris. Terminez les deux aventures pour rejoindre Johto.',
    it: 'Inizia con Alcide a Soffiolieve o Rina ad Alisopoli. Se inizi con Rina, rivivi i ricordi di Alcide dopo Iris. Completa entrambe le avventure per raggiungere Johto.',
    es: 'Empieza con Lucho en Pueblo Arcilla o con Nanci en Ciudad Engobe. Si eliges a Nanci, revive los recuerdos de Lucho tras vencer a Iris. Completa las dos aventuras para llegar a Johto.',
    ja: 'トウヤとカノコタウンから、またはメイとヒオウギシティから出発。メイを先に選ぶと、アイリスに勝った後にトウヤの記憶をたどります。二人の旅を終えるとジョウトへ進めます。',
  },
  'vol3.startWalkthrough': {
    en: 'Act 1 · Hilbert',
    fr: 'Acte 1 · Ludwig',
    it: 'Atto 1 · Alcide',
    es: 'Acto 1 · Lucho',
    ja: '第1幕 · トウヤ',
  },
  'vol3.startRosa': {
    en: 'Act 2 · Rosa',
    fr: 'Acte 2 · Écho',
    it: 'Atto 2 · Rina',
    es: 'Acto 2 · Nanci',
    ja: '第2幕 · メイ',
  },
  'vol3.johto': {
    en: 'Act 3 · Johto',
    fr: 'Acte 3 · Johto',
    it: 'Atto 3 · Johto',
    es: 'Acto 3 · Johto',
    ja: '第3幕 · ジョウト',
  },
  'vol3.both': {
    en: 'After both journeys',
    fr: 'Après les deux aventures',
    it: 'Dopo entrambe le avventure',
    es: 'Tras las dos aventuras',
    ja: '二人の旅を終えて',
  },
  'vol3.memories': {
    en: 'Hilbert’s memories',
    fr: 'Souvenirs de Ludwig',
    it: 'Ricordi di Alcide',
    es: 'Recuerdos de Lucho',
    ja: 'トウヤの記憶',
  },
  'vol3.later': {
    en: 'Two years later',
    fr: 'Deux ans plus tard',
    it: 'Due anni dopo',
    es: 'Dos años después',
    ja: '2年後',
  },
  'vol3.returnLabel': {
    en: 'Backtracking Sweep',
    fr: 'Retour sur les routes',
    it: 'Ritorno sui percorsi',
    es: 'Vuelta a las rutas',
    ja: '再訪ガイド',
  },
  'vol3.firstVisit': {
    en: 'First visit',
    fr: 'Première visite',
    it: 'Prima visita',
    es: 'Primera visita',
    ja: '初回の攻略',
  },
  'vol3.surfReturn': {
    en: 'Explore the water with Surf',
    fr: 'Explorez les eaux avec Surf',
    it: 'Esplora le acque con Surf',
    es: 'Explora las aguas con Surf',
    ja: 'なみのりで水辺を探索',
  },
  'vol3.rodReturn': {
    en: 'Super Rod fishing and the Dreamyard basement',
    fr: 'Pêche à la Méga Canne et sous-sol des Vestiges du Rêve',
    it: 'Pesca con il Super Amo e sotterranei del Cantiere dei Sogni',
    es: 'Pesca con la Supercaña y sótano del Solar de los Sueños',
    ja: 'すごいつりざおでの釣りと夢の跡地の地下',
  },
  'vol3.surfDirections': {
    en: 'After Alder gives you HM03 at the entrance to Twist Mountain, return to Route 1. Surf across the water to reach the trainers and pickups marked on the map.',
    fr: 'Après avoir reçu la HM03 de Goyah à l’entrée du Mont Foré, retournez sur la Route 1. Utilisez Surf pour rejoindre les Dresseurs et les objets indiqués sur la carte.',
    it: 'Dopo aver ricevuto la HM03 da Nardo all’ingresso del Monte Vite, torna al Percorso 1. Usa Surf per raggiungere gli Allenatori e gli strumenti indicati sulla mappa.',
    es: 'Cuando Mirto te dé la HM03 a la entrada del Monte Tuerca, vuelve a la Ruta 1. Usa Surf para llegar a los Entrenadores y objetos marcados en el mapa.',
    ja: 'ネジやまの入口でアデクからひでんマシン（HM03）を受け取ったら、1番道路へ戻ろう。なみのりで水を渡ると、地図に示したトレーナーや道具のところへ行ける。',
  },
  'vol3.rodDirections': {
    en: 'Get the Super Rod from Looker in Nuvema Town. Fish in the rippling water for a different set of encounters. In the Dreamyard, take the stairs down to face the basement trainers.',
    fr: 'Recevez la Méga Canne de Beladonis à Renouet. Pêchez dans les remous pour rencontrer d’autres Pokémon. Aux Vestiges du Rêve, empruntez les escaliers pour affronter les Dresseurs du sous-sol.',
    it: 'Ottieni il Super Amo da Bellocchio a Soffiolieve. Pesca nei mulinelli per incontrare Pokémon diversi. Al Cantiere dei Sogni, scendi le scale per affrontare gli Allenatori dei sotterranei.',
    es: 'Recoge la Supercaña de Handsome en Pueblo Arcilla. Pesca en los remolinos para encontrar otros Pokémon. En el Solar de los Sueños, baja las escaleras para enfrentarte a los Entrenadores del sótano.',
    ja: 'カノコタウンでハンサムからすごいつりざおを受け取ろう。水面の波紋で釣ると、違うポケモンに出会える。夢の跡地では階段を下り、地下のトレーナーに挑もう。',
  },
  'vol3.timeskipDescription': {
    en: 'Start with Rosa or choose Continue after Hilbert’s ending to meet her two years later.',
    fr: 'Commencez avec Écho ou sélectionnez Continuer après la fin de Ludwig pour la retrouver deux ans plus tard.',
    it: 'Inizia con Rina o scegli Continua dopo il finale di Alcide per incontrarla due anni dopo.',
    es: 'Empieza con Nanci o elige Continuar tras el final de Lucho para verla dos años después.',
    ja: 'メイで始めるか、トウヤの旅を終えて「つづきから」を選ぶと、2年後のメイの旅が始まります。',
  },
  'vol3.actContinue': {
    en: 'Wait for the game to save and return to the title screen. Choose Continue to play the other journey or, if both are complete, meet up and head to Johto.',
    fr: 'Après la sauvegarde, sélectionnez Continuer sur l’écran titre pour vivre l’autre aventure ou rejoindre Johto une fois les deux terminées.',
    it: 'Dopo il salvataggio, scegli Continua nella schermata del titolo per iniziare l’altra avventura o partire per Johto se hai completato entrambe.',
    es: 'Tras guardar, elige Continuar en la pantalla de título para jugar la otra historia o ir a Johto si ya completaste ambas.',
    ja: 'セーブ後、タイトル画面で「つづきから」を選ぶと、もう一人の旅が始まります。両方の旅を終えていれば、二人が合流してジョウトへ向かいます。',
  },
  'vol3.postgameContinue': {
    en: 'After Red, wait for the game to save. Choose Continue on the title screen to explore the postgame.',
    fr: 'Après Red, attendez la sauvegarde puis sélectionnez Continuer sur l’écran titre pour accéder à la suite.',
    it: 'Dopo Rosso, attendi il salvataggio e scegli Continua nella schermata del titolo per accedere al dopogioco.',
    es: 'Tras vencer a Rojo, espera a que se guarde la partida y elige Continuar en la pantalla de título para explorar el contenido adicional.',
    ja: 'レッド戦後、セーブが終わったらタイトル画面で「つづきから」を選び、クリア後の世界を冒険しましょう。',
  },
  'vol3.act2BannerEyebrow': {
    en: 'Act 2 of 3 · Two Years Later',
    fr: 'Acte 2 sur III · Deux ans plus tard (Unys Acte 2)',
    it: 'Atto 2 di III · Due anni dopo (Unima Atto 2)',
    es: 'Acto 2 de III · Dos años después (Teselia Acto 2)',
    ja: '第II部 / 全III部 · 二年後（第2幕 イッシュ）',
  },
  'vol3.act2BannerTitle': {
    en: 'Two Years Later: Memory Link, Locked PC Vault & Ecological Succession',
    fr: 'Deux ans plus tard : Chronolien, Coffre PC scellé & Succession écologique',
    it: 'Due anni dopo: Asse dei Ricordi, Caveau PC sigillato e Successione ecologica',
    es: 'Dos años después: Nexo Recuerdo, Bóveda PC sellada y Sucesión ecológica',
    ja: '二年後：おもいでリンク・PC保管庫封印・二年間の生態変化',
  },
  'vol3.act3BannerEyebrow': {
    en: 'Act 3 of 3 · Johto & Mt. Silver (PC Vault Reunion)',
    fr: 'Acte 3 sur III · Johto & Mont Argenté (Réunion du Coffre PC)',
    it: 'Atto 3 di III · Johto & Monte Argento (Riunione Caveau PC)',
    es: 'Acto 3 de III · Johto y Monte Plateado (Reunión Bóveda PC)',
    ja: '第III部 / 全III部 · ジョウト＆シロガネ山（PC保管庫再会）',
  },
  'vol3.act3BannerTitle': {
    en: 'Full PC Vault Reunion, 24 Retabled Johto Routes & 508-EV Bosses',
    fr: 'Réunion complète du Coffre PC, 24 routes de Johto & boss 508 EV',
    it: 'Riunione completa del Caveau PC, 24 percorsi di Johto e boss 508 EV',
    es: 'Reunión total de la Bóveda PC, 24 rutas de Johto y jefes 508 EV',
    ja: 'PC保管庫完全合流・ジョウト24ルート再編成・努力値508 EVのボス戦',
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
