import { STORAGE_KEYS, readStored, writeStored } from './storage';
import { createSubscriber } from 'svelte/reactivity';
/** UI messages shared by the guide and companion. */

import {
  applyFullGuideTranslation,
  ensureLangPackLoaded,
  onTranslateBusyChange,
  onTranslationDataChange,
  preloadLangPacks,
} from './i18n-content';

export { ensureLangPackLoaded, onTranslateBusyChange, preloadLangPacks };

export type GuideLang = 'en' | 'fr' | 'it' | 'es' | 'ja';

const LANG_KEY = STORAGE_KEYS.lang;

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
    en: 'Incompatible or corrupted Pokémon Unwritten save (90-block CRC16 validation failed).',
    fr: 'Sauvegarde Pokémon Unwritten incompatible ou endommagée. Échec du contrôle CRC16 des 90 blocs.',
    it: 'Salvataggio Pokémon Unwritten incompatibile o danneggiato. Verifica CRC16 dei 90 blocchi non riuscita.',
    es: 'Guardado de Pokémon Unwritten incompatible o dañado. Falló la validación CRC16 de los 90 bloques.',
    ja: 'Pokémon Unwritten のセーブデータに互換性がないか、破損しています。90ブロックの CRC16 検証に失敗しました。',
  },
  'error.codeTable': {
    en: 'Custom VCDIFF code tables are not supported.',
    fr: 'Les tables de codes VCDIFF personnalisées ne sont pas prises en charge.',
    it: 'Le tabelle di codici VCDIFF personalizzate non sono supportate.',
    es: 'No se admiten tablas de códigos VCDIFF personalizadas.',
    ja: 'カスタム VCDIFF コードテーブルには対応していません。',
  },
  'error.saveSize': {
    en: 'Unsupported save size. Expected a 2 MiB Pokémon Unwritten .sav/.srm file.',
    fr: 'Taille non prise en charge. Utilisez une sauvegarde Pokémon Unwritten de 2 Mio au format .sav/.srm.',
    it: 'Dimensione non supportata. Usa un salvataggio Pokémon Unwritten da 2 MiB in formato .sav/.srm.',
    es: 'Tamaño no admitido. Usa un guardado de Pokémon Unwritten de 2 MiB en formato .sav/.srm.',
    ja: 'サイズが違います。2 MiB の Pokémon Unwritten の .sav/.srm ファイルを選んでください。',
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
  'nav.shortFeatures': {
    en: 'Features',
    fr: 'Fonctions',
    it: 'Funzioni',
    es: 'Funciones',
    ja: '機能一覧',
  },
  'nav.shortMethods': {
    en: 'Methods',
    fr: 'Méthodes',
    it: 'Metodi',
    es: 'Métodos',
    ja: '設計方針',
  },
  'nav.shortCredits': {
    en: 'Credits',
    fr: 'Crédits',
    it: 'Crediti',
    es: 'Créditos',
    ja: 'クレジット',
  },
  'nav.shortReport': {
    en: 'Bug report',
    fr: 'Signaler',
    it: 'Segnala',
    es: 'Informar',
    ja: '不具合報告',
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
  'nav.unwritten': {
    en: 'Unwritten Trilogy',
    fr: 'Trilogie Unwritten',
    it: 'Trilogia Unwritten',
    es: 'Trilogía Unwritten',
    ja: 'Unwritten 三部作',
  },
  'nav.unwrittenShort': {
    en: 'Unwritten',
    fr: 'Unwritten',
    it: 'Unwritten',
    es: 'Unwritten',
    ja: 'Unwritten',
  },
  'nav.unwrittenTitle': {
    en: 'Unwritten Trilogy (Act 1 + Act 2 + Johto, New 3DS Exclusive)',
    fr: 'Trilogie Unwritten (Acte 1 + Acte 2 + Johto, exclusivité New 3DS)',
    it: 'Trilogia Unwritten (Atto 1 + Atto 2 + Johto, esclusiva New 3DS)',
    es: 'Trilogía Unwritten (Acto 1 + Acto 2 + Johto, exclusivo de New 3DS)',
    ja: 'Unwritten 三部作 (第1幕 + 第2幕 + ジョウト・New 3DS 専用)',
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

  'bug.title': {
    en: 'Report a bug',
    fr: 'Signaler un bug',
    it: 'Segnala un bug',
    es: 'Informar de un error',
    ja: '不具合を報告',
  },
  'bug.area': {
    en: 'Where did it happen?',
    fr: 'Où le problème est-il survenu ?',
    it: 'Dove si è verificato il problema?',
    es: '¿Dónde ocurrió el error?',
    ja: '問題が発生した場所',
  },
  'bug.web': {
    en: 'Website',
    fr: 'Site web',
    it: 'Sito web',
    es: 'Sitio web',
    ja: 'ウェブサイト',
  },
  'bug.patcher': {
    en: 'ROM patcher',
    fr: 'Outil de patch ROM',
    it: 'Strumento per applicare patch alle ROM',
    es: 'Parcheador de ROM',
    ja: 'ROMパッチツール',
  },
  'bug.3ds': {
    en: 'New Nintendo 3DS',
    fr: 'New Nintendo 3DS',
    it: 'New Nintendo 3DS',
    es: 'New Nintendo 3DS',
    ja: 'New ニンテンドー3DS',
  },
  'bug.details': {
    en: 'What did you do? What did you expect, and what happened?',
    fr: 'Qu’avez-vous fait ? Quel résultat attendiez-vous et qu’avez-vous obtenu ?',
    it: 'Cosa hai fatto? Cosa ti aspettavi e cosa è successo?',
    es: '¿Qué hiciste, qué esperabas y qué ocurrió?',
    ja: '操作手順、期待した結果、実際に起きたこと',
  },
  'bug.hint': {
    en: 'Include the version and device. Leave out personal information and passwords.',
    fr: 'Indiquez la version et l’appareil. Évitez les données personnelles et les mots de passe.',
    it: 'Indica la versione e il dispositivo. Ometti dati personali e password.',
    es: 'Incluye la versión y el dispositivo. Omite datos personales y contraseñas.',
    ja: 'バージョンと使用機種を記入してください。個人情報やパスワードは入力しないでください。',
  },
  'bug.image': {
    en: 'Screenshot (optional)',
    fr: 'Capture d’écran (facultatif)',
    it: 'Schermata (facoltativa)',
    es: 'Captura de pantalla (opcional)',
    ja: 'スクリーンショット（任意）',
  },
  'bug.resize': {
    en: 'PNG, JPEG, WebP or BMP up to 20 MB. Resized on your device to at most 1600 px.',
    fr: 'PNG, JPEG, WebP ou BMP de 20 Mo maximum. Taille réduite sur votre appareil à 1600 px maximum.',
    it: 'PNG, JPEG, WebP o BMP fino a 20 MB. Il dispositivo riduce il lato più lungo a un massimo di 1600 px.',
    es: 'PNG, JPEG, WebP o BMP de hasta 20 MB. Tu dispositivo reduce el lado más largo a un máximo de 1600 px.',
    ja: '20 MBまでのPNG、JPEG、WebP、BMPに対応。端末上で長辺を最大1600 pxに縮小します。',
  },
  'bug.log': {
    en: 'Telemetry log (optional, up to 8 MB)',
    fr: 'Journal de télémétrie (facultatif, 8 Mo maximum)',
    it: 'Registro di telemetria (facoltativo, massimo 8 MB)',
    es: 'Registro de telemetría (opcional, hasta 8 MB)',
    ja: 'テレメトリログ（任意、最大8 MB）',
  },
  'bug.where': {
    en: 'Where is the telemetry log?',
    fr: 'Où se trouve le journal de télémétrie ?',
    it: 'Dove si trova il registro di telemetria?',
    es: '¿Dónde está el registro de telemetría?',
    ja: 'テレメトリログの保存場所',
  },
  'bug.location': {
    en: 'Close the game. On Luma3DS, start at the root of the SD card. In Azahar, choose Open Azahar Folder and open sdmc. Then follow this path.',
    fr: 'Fermez le jeu. Sur Luma3DS, partez de la racine de la carte SD. Dans Azahar, choisissez Ouvrir le dossier Azahar puis ouvrez sdmc. Suivez ensuite ce chemin.',
    it: 'Chiudi il gioco. Su Luma3DS parti dalla radice della scheda SD. In Azahar scegli Apri cartella Azahar e apri sdmc. Poi segui questo percorso.',
    es: 'Cierra el juego. En Luma3DS, empieza en la raíz de la tarjeta SD. En Azahar, elige Abrir carpeta de Azahar y abre sdmc. Luego sigue esta ruta.',
    ja: 'ゲームを終了します。Luma3DSではSDカードの直下から、Azaharでは「Azaharフォルダーを開く」で表示されるsdmcフォルダーから、次のパスをたどります。',
  },
  'bug.variant': {
    en: 'For Unwritten, replace boundless-b2 with unwritten. Debug builds put logs in the replay subfolder.',
    fr: 'Pour Unwritten, remplacez boundless-b2 par unwritten. Les versions de débogage utilisent le sous-dossier replay.',
    it: 'Per Unwritten sostituisci boundless-b2 con unwritten. Le versioni di debug usano la sottocartella replay.',
    es: 'Para Unwritten, cambia boundless-b2 por unwritten. Las versiones de depuración usan la subcarpeta replay.',
    ja: 'Unwrittenではboundless-b2をunwrittenに置き換えてください。デバッグ版ではreplayサブフォルダーに保存されます。',
  },
  'bug.previous': {
    en: 'Already restarted once? Use telemetry_prev.otel.bin. You can also attach a .txt, .log or .jsonl log. Never send your save.',
    fr: 'Vous avez déjà redémarré une fois ? Utilisez telemetry_prev.otel.bin. Les journaux .txt, .log et .jsonl sont aussi acceptés. N’envoyez jamais votre sauvegarde.',
    it: 'Hai già riavviato una volta? Usa telemetry_prev.otel.bin. Puoi anche allegare un registro .txt, .log o .jsonl. Non inviare mai il salvataggio.',
    es: '¿Ya reiniciaste una vez? Usa telemetry_prev.otel.bin. También puedes adjuntar un registro .txt, .log o .jsonl. Nunca envíes tu partida guardada.',
    ja: '再起動した場合、直前のログは telemetry_prev.otel.bin です。 .txt 、 .log 、 .jsonl 形式のログも添付できます。セーブデータは送信しないでください。',
  },
  'bug.clear': {
    en: 'Remove attachments',
    fr: 'Retirer les pièces jointes',
    it: 'Rimuovi allegati',
    es: 'Quitar archivos adjuntos',
    ja: '添付ファイルを削除',
  },
  'bug.invalid': {
    en: 'Check the file types and sizes, or remove the attachments and try again.',
    fr: 'Vérifiez le format et la taille des fichiers ou retirez les pièces jointes et réessayez.',
    it: 'Controlla il formato e le dimensioni dei file oppure rimuovi gli allegati e riprova.',
    es: 'Comprueba el formato y el tamaño de los archivos o quita los adjuntos e inténtalo de nuevo.',
    ja: 'ファイルの種類とサイズを確認するか、添付ファイルを削除して再度お試しください。',
  },
  'bug.send': {
    en: 'Send report',
    fr: 'Envoyer le signalement',
    it: 'Invia segnalazione',
    es: 'Enviar informe',
    ja: '報告を送信',
  },
  'bug.sending': {
    en: 'Sending…',
    fr: 'Envoi en cours…',
    it: 'Invio in corso…',
    es: 'Enviando…',
    ja: '送信中…',
  },
  'bug.sent': {
    en: 'Report received',
    fr: 'Signalement reçu',
    it: 'Segnalazione ricevuta',
    es: 'Informe recibido',
    ja: '報告を受け付けました',
  },
  'bug.failed': {
    en: 'Couldn’t confirm delivery. Check your connection and try again.',
    fr: 'Envoi non confirmé. Vérifiez votre connexion et réessayez.',
    it: 'Invio non confermato. Controlla la connessione e riprova.',
    es: 'No se pudo confirmar el envío. Comprueba la conexión e inténtalo de nuevo.',
    ja: '送信を確認できませんでした。接続を確認して再度お試しください。',
  },
  'bug.limited': {
    en: 'Too many reports. Try again in a minute.',
    fr: 'Trop de signalements. Réessayez dans une minute.',
    it: 'Troppe segnalazioni. Riprova tra un minuto.',
    es: 'Demasiados informes. Vuelve a intentarlo en un minuto.',
    ja: '報告が多すぎます。一分後に再度お試しください。',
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
    en: 'Unofficial, non-commercial fan project  -  not affiliated with, endorsed by, or sponsored by Nintendo, Game Freak, Creatures Inc., or The Pokémon Company. Pokémon and all related trademarks belong to their respective owners.',
    fr: 'Projet fan non officiel et non commercial  -  non affilié, approuvé ou sponsorisé par Nintendo, Game Freak, Creatures Inc. ou The Pokémon Company. Pokémon et toutes les marques associées appartiennent à leurs propriétaires respectifs.',
    it: 'Progetto fan non ufficiale e non commerciale  -  non affiliato, approvato o sponsorizzato da Nintendo, Game Freak, Creatures Inc. o The Pokémon Company. Pokémon e tutti i relativi marchi appartengono ai rispettivi proprietari.',
    es: 'Proyecto fan no oficial y sin fines de lucro  -  no afiliado, respaldado ni patrocinado por Nintendo, Game Freak, Creatures Inc. ni The Pokémon Company. Pokémon y todas las marcas relacionadas pertenecen a sus respectivos propietarios.',
    ja: '非公式・非営利のファンプロジェクトです。任天堂・ゲームフリーク・クリーチャーズ・The Pokémon Company（株式会社ポケモン）とは一切関係ありません。Pokémonおよび各商標はそれぞれの権利者に帰属します。',
  },
  'credits.kicker': {
    en: 'Pokémon Unwritten · Open Attribution',
    fr: 'Pokémon Unwritten · Attributions',
    it: 'Pokémon Unwritten · Attribuzioni',
    es: 'Pokémon Unwritten · Atribuciones',
    ja: 'Pokémon Unwritten・クレジット',
  },
  'credits.title': {
    en: 'Credits, Patch Sources & Attributions',
    fr: 'Crédits, Sources des Patchs & Attributions',
    it: 'Crediti, Fonti delle Patch e Attribuzioni',
    es: 'Créditos, Fuentes de Parches y Atribuciones',
    ja: 'クレジット・パッチ出典・謝辞',
  },
  'features.kicker': {
    en: 'Pokémon Unwritten & Vol. I · What’s Included',
    fr: 'Pokémon Unwritten & Vol. I · Contenu',
    it: 'Pokémon Unwritten e Vol. I · Cosa include',
    es: 'Pokémon Unwritten y Vol. I · Qué incluye',
    ja: 'Pokémon Unwritten・Vol. I 収録内容',
  },
  'features.title': {
    en: 'Vol. I, Unwritten & New 3DS Features',
    fr: 'Fonctionnalités Vol. I, Unwritten & New 3DS',
    it: 'Funzioni Vol. I, Unwritten e New 3DS',
    es: 'Funciones Vol. I, Unwritten y New 3DS',
    ja: 'Vol. I・Unwritten・New 3DS の機能',
  },
  'unwritten.sinnohReserved': {
    en: 'Act III side quest · Available in Sinnoh',
    fr: 'Quête annexe de l’acte III · Disponible à Sinnoh',
    it: 'Missione secondaria dell’atto III · Disponibile a Sinnoh',
    es: 'Misión secundaria del acto III · Disponible en Sinnoh',
    ja: '第III幕のサブイベント・シンオウ地方で入手可能',
  },
  'unwritten.sinnohRegion': {
    en: 'Sinnoh · Act III',
    fr: 'Sinnoh · Acte III',
    it: 'Sinnoh · Atto III',
    es: 'Sinnoh · Acto III',
    ja: 'シンオウ地方・第III幕',
  },
  'unwritten.postgame': {
    en: 'After the true ending',
    fr: 'Après la vraie fin',
    it: 'Dopo il vero finale',
    es: 'Tras el final verdadero',
    ja: '真のエンディング後',
  },
  'unwritten.dragons': {
    en: 'Meet Reshiram at N’s Castle in Act I. In Act II, bring the Dark Stone to Dragonspiral Tower to awaken Zekrom.',
    fr: 'Rencontrez Reshiram au Palais de N dans l’acte I. Dans l’acte II, apportez le Galet Noir à la Tour Dragospire pour réveiller Zekrom.',
    it: 'Incontra Reshiram al Castello di N nell’atto I. Nell’atto II, porta la Scurolite alla Torre Dragospira per risvegliare Zekrom.',
    es: 'Encuentra a Reshiram en el Castillo de N en el acto I. En el acto II, lleva el Orbe Oscuro a la Torre Duodraco para despertar a Zekrom.',
    ja: '第一幕ではNの城でレシラムに出会います。第二幕ではダークストーンをリュウラセンの塔に持っていき、ゼクロムを目覚めさせましょう。',
  },
  'unwritten.unovaLegends': {
    en: 'Find Regirock, Regice and Registeel in the Underground Ruins, Latias and Latios in the Dreamyard, and Genesect in the P2 Laboratory.',
    fr: 'Retrouvez Regirock, Regice et Registeel dans les Ruines Enfouies, Latias et Latios aux Vestiges du Rêve et Genesect au Labo P2.',
    it: 'Trova Regirock, Regice e Registeel nelle Rovine Sotterranee, Latias e Latios al Cantiere dei Sogni e Genesect al Laboratorio P2.',
    es: 'Busca a Regirock, Regice y Registeel en las Ruinas Subterráneas, a Latias y Latios en el Solar de los Sueños y a Genesect en el Laboratorio P2.',
    ja: '地底遺跡ではレジロック、レジアイス、レジスチル、夢の跡地ではラティアスとラティオス、P2ラボではゲノセクトに出会えます。',
  },
  'unwritten.endingGift': {
    en: 'Press B at each of N’s three prompts to begin again with only level 5 Celebi.',
    fr: 'Appuyez sur B à chacune des trois questions de N pour repartir avec Celebi au niveau 5 comme seul Pokémon.',
    it: 'Premi B a ciascuna delle tre domande di N per ricominciare con il solo Celebi al livello 5.',
    es: 'Pulsa B en cada una de las tres preguntas de N para volver a empezar solo con Celebi al nivel 5.',
    ja: 'Nの三度の問いかけに毎回Bボタンを押すと、レベル5のセレビィだけで再出発します。',
  },
  'unwritten.giftRecovery': {
    en: 'Check your PC if your party was full. If both were full or you finished before the gift was added, make room and visit the Ilex Forest shrine.',
    fr: 'Si votre équipe était complète, vérifiez votre PC. Si les deux étaient pleins ou si vous avez terminé avant l’ajout du cadeau, faites de la place et visitez l’autel du Bois aux Chênes.',
    it: 'Se la squadra era al completo, controlla il PC. Se erano entrambi pieni o hai finito prima che fosse aggiunto il dono, fai spazio e visita il santuario del Bosco di Lecci.',
    es: 'Si tu equipo estaba lleno, revisa el PC. Si ambos estaban llenos o terminaste antes de que se añadiera el regalo, haz sitio y visita el santuario del Encinar.',
    ja: '手持ちがいっぱいならボックスを確認しましょう。両方ともいっぱいだった場合や、プレゼント追加前にクリアした場合は、空きを作ってウバメのもりのほこらを訪れましょう。',
  },
  'unwritten.sequence': {
    en: 'Poké Ball encounter',
    fr: 'Rencontre Poké Ball',
    it: 'Incontro nella Poké Ball',
    es: 'Encuentro en Poké Ball',
    ja: 'モンスターボールの出会い',
  },
  'unwritten.bw1PostgameTag': {
    en: 'Act 1 Postgame (Cap 75)',
    fr: 'Post-jeu NB1 (Niv. 75)',
    it: 'Post-gioco NB1 (Cap 75)',
    es: 'Postjuego BN1 (Cap 75)',
    ja: '第1幕 殿堂入り後 (上限75)',
  },
  'unwritten.bw1StoryBadgeTag': {
    en: 'Act 1 Story (Badge',
    fr: 'Histoire NB1 (Badge',
    it: 'Storia NB1 (Medaglia',
    es: 'Historia BN1 (Medalla',
    ja: '第1幕 本編 (バッジ',
  },
  'edition.eyebrow': {
    en: 'Choose Your Edition · Vol. II or Unwritten',
    fr: 'Choisissez votre édition · Vol. II ou Unwritten',
    it: 'Scegli la tua edizione · Vol. II o Unwritten',
    es: 'Elige tu edición · Vol. II o Unwritten',
    ja: 'エディション選択 · Vol. II / Unwritten',
  },
  'edition.heading': {
    en: 'Choose Your Game Edition',
    fr: 'Choisissez votre édition du jeu',
    it: 'Scegli la tua edizione del gioco',
    es: 'Elige tu edición del juego',
    ja: 'プレイするエディションを選択',
  },
  'edition.sub': {
    en: 'Switch between Vol. II (Unova & Johto) and Unwritten (full Act 1 + Act 2 + Johto trilogy). The walkthrough, route tables, bosses, and Pokédex update automatically.',
    fr: 'Basculez entre Vol. II (Unys & Johto) et Unwritten (trilogie complète Acte 1 + Acte 2 + Johto). Le guide, les routes, les boss et le Pokédex s’adaptent automatiquement.',
    it: 'Passa tra Vol. II (Unima & Johto) e Unwritten (trilogia completa Atto 1 + Atto 2 + Johto). Guida, percorsi, boss e Pokédex si aggiornano automaticamente.',
    es: 'Cambia entre Vol. II (Teselia & Johto) y Unwritten (trilogía completa Acto 1 + Acto 2 + Johto). La guía, las rutas, los jefes y la Pokédex se actualizan automáticamente.',
    ja: 'Vol. II（イッシュ＆ジョウト）と Unwritten（第1幕＋第2幕＋ジョウト完全三部作）を切り替えます。攻略チャート、出現テーブル、ボス、図鑑が自動で切り替わります。',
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
  'edition.unwrittenTitle': {
    en: 'Unwritten · The Complete Trilogy',
    fr: 'Unwritten · La Trilogie Complète',
    it: 'Unwritten · La Trilogia Completa',
    es: 'Unwritten · La Trilogía Completa',
    ja: 'Unwritten · 完全三部作',
  },
  'edition.unwrittenTag': {
    en: '32 Badges · 5 Regions · New 3DS Exclusive',
    fr: '32 Badges · 5 Régions · Exclusivité New 3DS',
    it: '32 Medaglie · 5 Regioni · Esclusiva New 3DS',
    es: '32 Medallas · 5 Regiones · Exclusivo New 3DS',
    ja: 'バッジ32個・5地方 · New 3DS 専用',
  },
  'edition.unwrittenPitch': {
    en: 'Play all three main stories back-to-back: Act I (Black & White), Act II (Black & White 2 through Giant Chasm’s Fracture), and Act III (fresh-start Johto, then Kanto and both Returns), then unlock every act’s post-game together.',
    fr: 'Vivez les trois histoires à la suite : Acte I (Noir & Blanc), Acte II (Noir & Blanc 2 jusqu’à la Fracture de la Grotte Cyclopéenne) et Acte III (Johto, puis Kanto et les deux Retours), puis tous les post-jeux réunis.',
    it: 'Gioca le tre storie di seguito: Atto I (Nero & Bianco), Atto II (Nero & Bianco 2 fino alla Frattura della Fossa Gigante) e Atto III (Johto, poi Kanto e i due Ritorni), poi sblocca insieme tutti i dopogiochi.',
    es: 'Juega las tres historias seguidas: Acto I (Negro y Blanco), Acto II (Negro y Blanco 2 hasta la Fractura del Boquete Gigante) y Acto III (Johto, y después Kanto y los dos Regresos), y desbloquea juntos todos los post-juegos.',
    ja: '第I幕（ブラック＆ホワイト）、第II幕（ブラック＆ホワイト2／ジャイアントホールの亀裂）、第III幕（ジョウト、続いてカントーと二度の帰還）の三幕を連続で攻略し、全幕のクリア後を一挙に解放します。',
  },
  'edition.unwrittenCampaign': {
    en: '27 Story Chapters + Post Game · Unova, Johto, Kanto & Sinnoh',
    fr: '27 chapitres d’histoire + Post-jeu · Unys, Johto, Kanto et Sinnoh',
    it: '27 capitoli storia + Dopogioco · Unima, Johto, Kanto e Sinnoh',
    es: '27 capítulos de historia + Post-juego · Teselia, Johto, Kanto y Sinnoh',
    ja: '本編全27章＋クリア後 · イッシュ・ジョウト・カントー・シンオウ',
  },
  'edition.unwrittenPlatform': {
    en: 'Native New Nintendo 3DS & Azahar (Exclusive)',
    fr: 'New Nintendo 3DS natif & Azahar (exclusif)',
    it: 'New Nintendo 3DS nativo & Azahar (esclusiva)',
    es: 'New Nintendo 3DS nativo y Azahar (exclusivo)',
    ja: 'New ニンテンドー3DS ネイティブ / Azahar 専用',
  },
  'edition.unwrittenSave': {
    en: '2 MiB Native Trilogy Save · 1,025 Gen 1-9',
    fr: 'Sauvegarde 2 Mio Trilogie · 1 025 Gén 1-9',
    it: 'Salvataggio 2 MiB Trilogia · 1,025 Gen 1-9',
    es: 'Partida 2 MiB Trilogía · 1,025 Gen 1-9',
    ja: '2 MiB トリロジーセーブ · 全1,025種 (第1-9世代)',
  },
  'edition.unwrittenWho': {
    en: 'Following both generations of Unova trainers across Unova, Johto, Kanto, and Sinnoh on New Nintendo 3DS.',
    fr: 'Suivez deux générations de Dresseurs à travers Unys, Johto, Kanto et Sinnoh sur New Nintendo 3DS.',
    it: 'Segui due generazioni di Allenatori attraverso Unima, Johto, Kanto e Sinnoh su New Nintendo 3DS.',
    es: 'Sigue a dos generaciones de Entrenadores por Teselia, Johto, Kanto y Sinnoh en New Nintendo 3DS.',
    ja: 'New Nintendo 3DSでイッシュ、ジョウト、カントー、シンオウのすべてを巡る方に。',
  },
  'edition.selectUnwritten': {
    en: 'Select Unwritten',
    fr: 'Choisir Unwritten',
    it: 'Seleziona Unwritten',
    es: 'Elegir Unwritten',
    ja: 'Unwritten を選択',
  },
  'unwritten.editionVol2Sub': {
    en: 'Unova + Johto (13 Chapters)',
    fr: 'Unys + Johto (13 chapitres)',
    it: 'Unima + Johto (13 capitoli)',
    es: 'Teselia + Johto (13 capítulos)',
    ja: 'イッシュ＋ジョウト（全13章）',
  },
  'unwritten.editionUnwrittenSub': {
    en: '3-Act Trilogy · Acts I, II & III + Post Game',
    fr: 'Trilogie en 3 actes · Actes I, II et III + Post-jeu',
    it: 'Trilogia in 3 atti · Atti I, II e III + Dopogioco',
    es: 'Trilogía en 3 actos · Actos I, II y III + Post-juego',
    ja: '全3幕トリロジー · 第I・II・III幕＋クリア後',
  },
  'unwritten.starter.snivy': {
    en: 'Bianca takes Oshawott and Cheren takes Tepig. Pick up Panpour in the Dreamyard and save its Water attacks for Chili’s Pansear.',
    fr: 'Bianca choisit Moustillon et Tcheren prend Gruikui. Récupérez Flotajou aux Vestiges du Rêve et gardez ses attaques Eau pour le Flamajou d’Armando.',
    it: 'Belle sceglie Oshawott e Komor prende Tepig. Ritira Panpour al Cantiere dei Sogni e riserva le sue mosse Acqua al Pansear di Chicco.',
    es: 'Bel elige a Oshawott y Cheren a Tepig. Recoge a Panpour en el Solar de los Sueños y reserva sus ataques de Agua para el Pansear de Zeo.',
    ja: 'ベルはミジュマル、チェレンはポカブを選ぶ。夢の跡地でヒヤップをもらい、ポッドのバオップにみず技で挑もう。',
  },
  'unwritten.starter.tepig': {
    en: 'Bianca takes Snivy and Cheren takes Oshawott. Pick up Pansage in the Dreamyard and save its Grass attacks for Cress’s Panpour.',
    fr: 'Bianca choisit Vipélierre et Tcheren prend Moustillon. Récupérez Feuillajou aux Vestiges du Rêve et gardez ses attaques Plante pour le Flotajou de Noa.',
    it: 'Belle sceglie Snivy e Komor prende Oshawott. Ritira Pansage al Cantiere dei Sogni e riserva le sue mosse Erba al Panpour di Maisello.',
    es: 'Bel elige a Snivy y Cheren a Oshawott. Recoge a Pansage en el Solar de los Sueños y reserva sus ataques de Planta para el Panpour de Maíz.',
    ja: 'ベルはツタージャ、チェレンはミジュマルを選ぶ。夢の跡地でヤナップをもらい、コーンのヒヤップにくさ技で挑もう。',
  },
  'unwritten.starter.oshawott': {
    en: 'Bianca takes Tepig and Cheren takes Snivy. Pick up Pansear in the Dreamyard and save its Fire attacks for Cilan’s Pansage.',
    fr: 'Bianca choisit Gruikui et Tcheren prend Vipélierre. Récupérez Flamajou aux Vestiges du Rêve et gardez ses attaques Feu pour le Feuillajou de Rachid.',
    it: 'Belle sceglie Tepig e Komor prende Snivy. Ritira Pansear al Cantiere dei Sogni e riserva le sue mosse Fuoco al Pansage di Spighetto.',
    es: 'Bel elige a Tepig y Cheren a Snivy. Recoge a Pansear en el Solar de los Sueños y reserva sus ataques de Fuego para el Pansage de Millo.',
    ja: 'ベルはポカブ、チェレンはツタージャを選ぶ。夢の跡地でバオップをもらい、デントのヤナップにほのお技で挑もう。',
  },
  'unwritten.coverKicker': {
    en: 'ACT I · ACT II · ACT III · KANTO · SINNOH · NEW 3DS EXCLUSIVE',
    fr: 'ACTE I · ACTE II · ACTE III · KANTO · SINNOH · EXCLUSIVITÉ NEW 3DS',
    it: 'ATTO I · ATTO II · ATTO III · KANTO · SINNOH · ESCLUSIVA NEW 3DS',
    es: 'ACTO I · ACTO II · ACTO III · KANTO · SINNOH · EXCLUSIVO NEW 3DS',
    ja: '第I幕・第II幕・第III幕・カントー・シンオウ · New 3DS 専用',
  },
  'unwritten.coverSub': {
    en: 'Play all three acts back-to-back: Hilbert in Act I, Rosa through Giant Chasm’s Fracture in Act II, and Johto in Act III. Clear the true ending to open Unova’s Leagues, Connected Kanto’s 8 Gyms, Mt. Silver, and the full Sinnoh region.',
    fr: 'Vivez les trois actes à la suite : Ludwig dans l’Acte I, Écho jusqu’à la Fracture de la Grotte Cyclopéenne dans l’Acte II, puis Johto dans l’Acte III. Terminez la vraie fin pour ouvrir les Ligues d’Unys, les 8 Arènes de Kanto, le Mont Argenté et toute la région de Sinnoh.',
    it: 'Gioca tutti e tre gli atti di seguito: Alcide nell’Atto I, Rina fino alla Frattura della Fossa Gigante nell’Atto II e Johto nell’Atto III. Completa il vero finale per aprire le Leghe di Unima, le 8 Palestre di Kanto, il Monte Argento e l’intera regione di Sinnoh.',
    es: 'Juega los tres actos seguidos: Lucho en el Acto I, Nanci hasta la Fractura del Boquete Gigante en el Acto II y Johto en el Acto III. Completa el final verdadero para abrir las Ligas de Teselia, los 8 Gimnasios de Kanto, el Monte Plateado y toda la región de Sinnoh.',
    ja: '第I幕（トウヤ）、第II幕（メイ・ジャイアントホールの亀裂）、第III幕（ジョウト）の三幕を連続攻略。真エンディング後はイッシュのリーグ、カントーの8ジム、シロガネ山、さらにシンオウ地方全域が解放されます。',
  },
  'unwritten.startWalkthrough': {
    en: 'Start Act I · Hilbert',
    fr: 'Commencer l’Acte I · Ludwig',
    it: 'Inizia l’Atto I · Alcide',
    es: 'Empezar Acto I · Lucho',
    ja: '第I幕を始める · トウヤ',
  },
  'unwritten.startRosa': {
    en: 'Act II · Rosa',
    fr: 'Acte II · Écho',
    it: 'Atto II · Rina',
    es: 'Acto II · Nanci',
    ja: '第II幕 · メイ',
  },
  'unwritten.johto': {
    en: 'Act III · HeartGold & SoulSilver',
    fr: 'Acte III · Or HeartGold & Argent SoulSilver',
    it: 'Atto III · Oro HeartGold & Argento SoulSilver',
    es: 'Acto III · Oro HeartGold y Plata SoulSilver',
    ja: '第III幕 · ハートゴールド・ソウルシルバー',
  },
  'unwritten.both': {
    en: 'After All Three Acts',
    fr: 'Après les trois actes',
    it: 'Dopo tutti e tre gli atti',
    es: 'Tras los tres actos',
    ja: '三幕完結後',
  },
  'unwritten.postgameBandTitle': {
    en: 'Post Game',
    fr: 'Post-jeu',
    it: 'Dopogioco',
    es: 'Post-juego',
    ja: 'クリア後',
  },
  'unwritten.postgameBandSub': {
    en: 'Explore Unova’s Leagues, Kanto’s 8 Gyms, Indigo Plateau & Mt. Silver, and fly from Mistralton Airfield to Sinnoh.',
    fr: 'Explorez les Ligues d’Unys, les 8 Arènes de Kanto, le Plateau Indigo et le Mont Argenté, puis envolez-vous de Parsemille vers Sinnoh.',
    it: 'Esplora le Leghe di Unima, le 8 Palestre di Kanto, l’Altopiano Blu e il Monte Argento, poi vola da Ponentopoli a Sinnoh.',
    es: 'Explora las Ligas de Teselia, los 8 Gimnasios de Kanto, la Meseta Añil y el Monte Plateado, y vuela desde Ciudad Loza hasta Sinnoh.',
    ja: 'イッシュのリーグ、カントーの8ジム、セキエイ高原とシロガネ山を巡り、フキヨセ飛行場からシンオウ地方へ旅立ちましょう。',
  },
  'unwritten.memories': {
    en: 'Hilbert’s memories',
    fr: 'Souvenirs de Ludwig',
    it: 'Ricordi di Alcide',
    es: 'Recuerdos de Lucho',
    ja: 'トウヤの記憶',
  },
  'unwritten.later': {
    en: 'Two years later',
    fr: 'Deux ans plus tard',
    it: 'Due anni dopo',
    es: 'Dos años después',
    ja: '二年後',
  },
  'unwritten.returnLabel': {
    en: 'Backtracking Sweep',
    fr: 'Retour sur les routes',
    it: 'Ritorno sui percorsi',
    es: 'Vuelta a las rutas',
    ja: '再訪ガイド',
  },
  'unwritten.firstVisit': {
    en: 'First visit',
    fr: 'Première visite',
    it: 'Prima visita',
    es: 'Primera visita',
    ja: '初回の攻略',
  },
  'unwritten.surfReturn': {
    en: 'Explore the water with Surf',
    fr: 'Explorez les eaux avec Surf',
    it: 'Esplora le acque con Surf',
    es: 'Explora las aguas con Surf',
    ja: 'なみのりで水辺を探索',
  },
  'unwritten.rodReturn': {
    en: 'Super Rod fishing and the Dreamyard basement',
    fr: 'Pêche à la Méga Canne et sous-sol des Vestiges du Rêve',
    it: 'Pesca con il Super Amo e sotterranei del Cantiere dei Sogni',
    es: 'Pesca con la Supercaña y sótano del Solar de los Sueños',
    ja: 'すごいつりざおでの釣りと夢の跡地の地下',
  },
  'unwritten.surfDirections': {
    en: 'After Alder gives you HM03 at the entrance to Twist Mountain, return to Route 1. Surf across the water to reach the trainers and pickups marked on the map.',
    fr: 'Après avoir reçu la HM03 de Goyah à l’entrée du Mont Foré, retournez sur la Route 1. Utilisez Surf pour rejoindre les Dresseurs et les objets indiqués sur la carte.',
    it: 'Dopo aver ricevuto la HM03 da Nardo all’ingresso del Monte Vite, torna al Percorso 1. Usa Surf per raggiungere gli Allenatori e gli strumenti indicati sulla mappa.',
    es: 'Cuando Mirto te dé la HM03 a la entrada del Monte Tuerca, vuelve a la Ruta 1. Usa Surf para llegar a los Entrenadores y objetos marcados en el mapa.',
    ja: 'ネジやまの入口でアデクからひでんマシン（HM03）を受け取ったら、1番道路へ戻ろう。なみのりで水を渡ると、地図に示したトレーナーや道具のところへ行ける。',
  },
  'unwritten.rodDirections': {
    en: 'Get the Super Rod from Looker in Nuvema Town. Fish in the rippling water for a different set of encounters. In the Dreamyard, take the stairs down to face the basement trainers.',
    fr: 'Recevez la Méga Canne de Beladonis à Renouet. Pêchez dans les remous pour rencontrer d’autres Pokémon. Aux Vestiges du Rêve, empruntez les escaliers pour affronter les Dresseurs du sous-sol.',
    it: 'Ottieni il Super Amo da Bellocchio a Soffiolieve. Pesca nei mulinelli per incontrare Pokémon diversi. Al Cantiere dei Sogni, scendi le scale per affrontare gli Allenatori dei sotterranei.',
    es: 'Recoge la Supercaña de Handsome en Pueblo Arcilla. Pesca en los remolinos para encontrar otros Pokémon. En el Solar de los Sueños, baja las escaleras para enfrentarte a los Entrenadores del sótano.',
    ja: 'カノコタウンでハンサムからすごいつりざおを受け取ろう。水面の波紋で釣ると、違うポケモンに出会える。夢の跡地では階段を下り、地下のトレーナーに挑もう。',
  },
  'unwritten.act1Continue': {
    en: 'The game saves and stores Hilbert’s team for later, then the credits roll. After THE END, choose Continue at the title screen to begin Act II as Rosa two years later.',
    fr: 'Le jeu sauvegarde et met l’équipe de Ludwig de côté pour plus tard, puis le générique défile. Après THE END, sélectionnez Continuer sur l’écran titre pour lancer l’Acte II avec Écho deux ans plus tard.',
    it: 'Il gioco salva e mette da parte la squadra di Alcide per dopo, poi scorrono i titoli di coda. Dopo THE END, scegli Continua nella schermata del titolo per iniziare l’Atto II con Rina due anni dopo.',
    es: 'La partida se guarda, el equipo de Lucho se reserva para más adelante y aparecen los créditos. Tras THE END, elige Continuar en la pantalla de título para empezar el Acto II con Nanci dos años después.',
    ja: 'セーブされてトウヤの手持ちが保管され、スタッフロールが流れます。「THE END」のあと、タイトル画面で「つづきから」を選び、二年後のメイによる第II幕を始めましょう。',
  },
  'unwritten.act2Continue': {
    en: 'After Ghetsis triggers the Pokédex Fracture and locks Rosa’s Act II team away until you return, the game saves and the credits roll. After THE END, choose Continue at the title screen to wake up in Aspertia City for Act III.',
    fr: 'Une fois la Fracture du Pokédex déclenchée par Ghetis et l’équipe de l’Acte II d’Écho mise à l’écart jusqu’à votre retour, le jeu sauvegarde et le générique défile. Après THE END, choisissez Continuer pour vous réveiller à Pavonnay et démarrer l’Acte III.',
    it: 'Dopo che Ghecis innesca la Frattura del Pokédex e mette al sicuro la squadra dell’Atto II di Rina fino al tuo ritorno, il gioco salva e scorrono i titoli di coda. Dopo THE END, scegli Continua per risvegliarti ad Alisopoli nell’Atto III.',
    es: 'Tras la Fractura de la Pokédex provocada por Ghechis que bloquea el equipo del Acto II de Nanci hasta tu regreso, la partida se guarda y aparecen los créditos. Tras THE END, elige Continuar para despertar en Ciudad Engobe en el Acto III.',
    ja: 'ゲーチスがポケモン図鑑の亀裂を引き起こして第II幕の手持ちが隔離されると、セーブされてスタッフロールが流れます。「THE END」のあと、タイトル画面で「つづきから」を選び、ヒオウギシティで第III幕を始めましょう。',
  },
  'unwritten.act3Continue': {
    en: 'Repeat your Act I answer for Hilbert or reverse it for Rosa. You keep only that Trainer’s Pokémon and era. Press B at each of N’s three prompts to keep both Trainers and eras. You lose all your Pokémon and start again with only level 5 Celebi.',
    fr: 'Répétez votre réponse de l’acte I pour Ludwig ou inversez-la pour Écho. Vous ne gardez que ses Pokémon et son époque. Appuyez sur B à chacune des trois questions de N pour garder les deux héros et les deux époques. Vous perdez tous vos Pokémon et repartez avec Celebi au niveau 5 comme seul Pokémon.',
    it: 'Ripeti la risposta del primo atto per Alcide o cambiala per Rina. Conserverai solo i suoi Pokémon e la sua epoca. Premi B a ciascuna delle tre domande di N per tenere entrambi i protagonisti e le due epoche. Perdi tutti i tuoi Pokémon e ricominci con il solo Celebi al livello 5.',
    es: 'Repite tu respuesta del acto I para conservar a Lucho o cámbiala para conservar a Nanci. Solo mantendrás sus Pokémon y su época. Pulsa B en cada una de las tres preguntas de N para conservar a los dos protagonistas y ambas épocas. Pierdes todos tus Pokémon y vuelves a empezar solo con Celebi al nivel 5.',
    ja: '第一幕と同じ答えならトウヤ、逆ならメイの時代とポケモンだけが残ります。Nの三度の問いかけに毎回Bボタンを押すと、両方の主人公と時代を選べますが、残るのはレベル5のセレビィだけです。',
  },
  'unwritten.actContinue': {
    en: 'The game saves and the credits roll. After THE END, choose Continue at the title screen to advance to the next act of the trilogy.',
    fr: 'Le jeu sauvegarde et le générique défile. Après THE END, choisissez Continuer sur l’écran titre pour passer à l’acte suivant de la trilogie.',
    it: 'Il gioco salva e scorrono i titoli di coda. Dopo THE END, scegli Continua nella schermata del titolo per passare all’atto successivo della trilogia.',
    es: 'La partida se guarda y aparecen los créditos. Tras THE END, elige Continuar en la pantalla de título para pasar al siguiente acto de la trilogía.',
    ja: 'セーブされてスタッフロールが流れます。「THE END」のあと、タイトル画面で「つづきから」を選んで次の幕へ進みましょう。',
  },
  'unwritten.postgameContinue': {
    en: 'Defeating Red atop Mt. Silver caps the Johto & Kanto summit. Speak to the pilot at Mistralton Airfield whenever you are ready to start Sinnoh in Twinleaf Town.',
    fr: 'Vaincre Red au Mont Argenté couronne Johto et Kanto. Parlez au pilote sur la piste de Parsemille dès que vous êtes prêt à partir pour Bonaugure à Sinnoh.',
    it: 'Sconfiggere Rosso sul Monte Argento conclude la scalata di Johto e Kanto. Parla con il pilota all’aeroporto di Ponentopoli per partire verso Duefoglie a Sinnoh.',
    es: 'Derrotar a Rojo en el Monte Plateado culmina Johto y Kanto. Habla con el piloto en el aeródromo de Ciudad Loza cuando quieras volar a Pueblo Hojaverde en Sinnoh.',
    ja: 'シロガネ山でレッドに勝利するとジョウト・カントー編の頂点に到達します。準備ができたらフキヨセ飛行場のパイロットに話しかけ、シンオウ地方のフタバタウンへ出発しましょう。',
  },
  'unwritten.sinnohContinue': {
    en: 'Defeating Champion Cynthia unlocks your full multi-region PC, the Battle Zone, five Battle Frontier facilities, and all 18 Sinnoh legendaries to finish all 1,025 National Dex species.',
    fr: 'Vaincre la Maîtresse Cynthia débloque le PC multirégional, la Zone de Combat, les cinq bâtiments de la Zone de Combat et les 18 légendaires de Sinnoh pour compléter les 1,025 espèces du Pokédex National.',
    it: 'Sconfiggere la Campionessa Camilla sblocca il PC multiregione, la Zona Lotta, i cinque edifici del Parco Lotta e tutti i 18 leggendari di Sinnoh per completare le 1,025 specie del Pokédex Nazionale.',
    es: 'Derrotar a la Campeona Cintia desbloquea el PC multirregión, la Zona de Combate, los cinco edificios del Frente Batalla y los 18 legendarios de Sinnoh para completar las 1,025 especies de la Pokédex Nacional.',
    ja: 'チャンピオン・シロナに勝利すると複数地方のPC、バトルゾーン、五つのバトルフロンティア施設、そしてシンオウの伝説18種が解放され、全国図鑑1,025種を完成できます。',
  },
};

function readSavedLang(): GuideLang {
  try {
    if (typeof localStorage !== 'undefined') {
      const saved = readStored(LANG_KEY) as GuideLang | null;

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

  writeStored(LANG_KEY, lang);

  if (typeof document !== 'undefined') {
    document.documentElement.lang = lang;
    applyDomI18n();
    applyFullGuideTranslation(lang);
  }

  for (const fn of listeners) {
    fn(lang);
  }
}

function onLangChange(fn: (lang: GuideLang) => void): () => void {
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
