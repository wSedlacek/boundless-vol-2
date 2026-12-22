import type { GuideLang } from './i18n';

export type LangRow = Record<Exclude<GuideLang, 'en'>, string>;

/**
 * Built-in exact-phrase translation dictionary (FR, IT, ES, JA) for offline guide chrome localization.
 * Keep the original casing of protected identifiers for the translation inventory.
 */
export const PHRASE_DICT: Record<string, LangRow> = {
  'pokémon changes': {
    fr: 'Modifications des Pokémon',
    it: 'Modifiche ai Pokémon',
    es: 'Cambios en los Pokémon',
    ja: 'ポケモンの変更点',
  },
  'virbank sound boost (preview) ×1.2': {
    fr: 'Son à Ondes-sur-Mer (aperçu) ×1.2',
    it: 'Suono a Zondopoli (anteprima) ×1.2',
    es: 'Sonido en Hormigón (vista previa) ×1.2',
    ja: 'タチワキの音技強化（試験版）×1.2',
  },
  'upstream patches': {
    fr: 'Patchs d’origine',
    it: 'Patch originali',
    es: 'Parches de origen',
    ja: '配布元のパッチ',
  },
  // Topbar & Navigation
  reference: { fr: 'Référence', it: 'Riferimento', es: 'Referencia', ja: 'データ' },
  ref: { fr: 'Réf', it: 'Rif', es: 'Ref', ja: '資料' },
  types: { fr: 'Types', it: 'Tipi', es: 'Tipos', ja: 'タイプ' },
  pokédex: { fr: 'Pokédex', it: 'Pokédex', es: 'Pokédex', ja: '図鑑' },
  dex: { fr: 'Dex', it: 'Dex', es: 'Dex', ja: '図鑑' },
  walkthrough: { fr: 'Aventure', it: 'Guida', es: 'Guía', ja: '攻略' },
  guide: { fr: 'Guide', it: 'Guida', es: 'Guía', ja: '攻略' },
  starter: { fr: 'Starter', it: 'Starter', es: 'Inicial', ja: '御三家' },
  easy: { fr: 'Facile', it: 'Facile', es: 'Fácil', ja: 'アシスト' },
  normal: { fr: 'Normal', it: 'Normale', es: 'Normal', ja: 'ノーマル' },
  challenge: { fr: 'Défi', it: 'Sfida', es: 'Desafío', ja: 'チャレンジ' },
  'easy mode': { fr: 'Mode Facile', it: 'Modalità Facile', es: 'Modo Fácil', ja: 'アシストモード' },
  'normal mode': { fr: 'Mode Normal', it: 'Modalità Normale', es: 'Modo Normal', ja: 'ノーマルモード' },
  'challenge mode': { fr: 'Mode Défi', it: 'Modalità Sfida', es: 'Modo Desafío', ja: 'チャレンジモード' },
  auto: { fr: 'Auto', it: 'Auto', es: 'Auto', ja: '自動' },
  light: { fr: 'Clair', it: 'Chiaro', es: 'Claro', ja: 'ライト' },
  dark: { fr: 'Sombre', it: 'Scuro', es: 'Oscuro', ja: 'ダーク' },
  top: { fr: 'Haut', it: 'Su', es: 'Arriba', ja: '先頭' },
  'back to top': { fr: 'Haut de page', it: 'Torna su', es: 'Volver arriba', ja: '先頭へ戻る' },

  // Companion Ribbon
  'world map': { fr: 'Carte', it: 'Mappa', es: 'Mapa', ja: 'マップ' },
  tutors: { fr: 'Maîtres', it: 'Insegnam.', es: 'Tutores', ja: '教え技' },
  facilities: { fr: 'Lieux', it: 'Strutture', es: 'Instalac.', ja: '施設' },
  '3ds patcher': { fr: 'Patcheur 3DS', it: 'Patcher 3DS', es: 'Parcheador 3DS', ja: '3DSパッチ' },
  team: { fr: 'Équipe', it: 'Squadra', es: 'Equipo', ja: '手持ち' },
  'active party': { fr: 'Équipe active', it: 'Squadra attiva', es: 'Equipo activo', ja: '現在の手持ち' },
  'open team hub →': { fr: 'Ouvrir l’Équipe →', it: 'Apri Squadra →', es: 'Abrir Equipo →', ja: '手持ち管理へ →' },
  'team hub →': { fr: 'Hub Équipe →', it: 'Hub Squadra →', es: 'Hub Equipo →', ja: '手持ち管理 →' },
  'no active party synced yet': {
    fr: 'Aucune équipe synchronisée',
    it: 'Nessuna squadra sincronizzata',
    es: 'Sin equipo sincronizado aún',
    ja: '手持ちはまだ同期されていません',
  },
  'connect 3ds livesync or import a local .sav file to inspect your party anywhere.': {
    fr: 'Connectez 3DS LiveSync ou importez un fichier .sav local pour voir votre équipe partout.',
    it: 'Collega 3DS LiveSync o importa un file .sav locale per consultare la squadra ovunque.',
    es: 'Conecta 3DS LiveSync o importa un archivo .sav local para ver tu equipo en cualquier momento.',
    ja: '3DS LiveSyncに接続するかローカルの .sav を読み込むと、どこからでも手持ちを確認できます。',
  },
  'import save / sync': { fr: 'Importer / Sync', it: 'Importa / Sync', es: 'Importar / Sync', ja: '読込・同期' },

  // Breadcrumbs & Section Titles
  'map & contents': { fr: 'Carte & Sommaire', it: 'Mappa e Indice', es: 'Mapa e Índice', ja: 'マップ・目次' },
  'map & table of contents': {
    fr: 'Carte & Table des Matières',
    it: 'Mappa e Indice',
    es: 'Mapa y Tabla de Contenidos',
    ja: 'マップ・目次',
  },
  'controls, bag & options': {
    fr: 'Contrôles, Sac & Options',
    it: 'Comandi, Borsa e Opzioni',
    es: 'Controles, Mochila y Opciones',
    ja: '操作・バッグ・設定',
  },
  "trainer's school": {
    fr: 'École des Dresseurs',
    it: 'Scuola Allenatori',
    es: 'Escuela de Entrenadores',
    ja: 'トレーナースクール',
  },
  'trainer’s school': {
    fr: 'École des Dresseurs',
    it: 'Scuola Allenatori',
    es: 'Escuela de Entrenadores',
    ja: 'トレーナースクール',
  },
  '18×18 type effectiveness chart': {
    fr: 'Table des Types 18×18',
    it: 'Tabella Tipi 18×18',
    es: 'Tabla de Tipos 18×18',
    ja: '18×18 タイプ相性表',
  },
  'reference compendium': {
    fr: 'Compendium de Référence',
    it: 'Compendio di Riferimento',
    es: 'Compendio de Referencia',
    ja: 'リファレンスデータ集',
  },
  'complete reference compendium': {
    fr: 'Compendium de Référence Complet',
    it: 'Compendio di Riferimento Completo',
    es: 'Compendio de Referencia Completo',
    ja: '完全リファレンスデータ集',
  },
  'trainer profile & livesync': {
    fr: 'Profil Dresseur & LiveSync',
    it: 'Profilo Allenatore & LiveSync',
    es: 'Perfil de Entrenador y LiveSync',
    ja: 'トレーナープロフィール・同期',
  },
  '3ds cia & rom patcher': {
    fr: 'Patcheur 3DS CIA & ROM',
    it: 'Patcher 3DS CIA e ROM',
    es: 'Parcheador 3DS CIA y ROM',
    ja: '3DS CIA・ROM パッチャー',
  },
  'new 3ds cia & rom patcher': {
    fr: 'Patcheur New 3DS CIA & ROM',
    it: 'Patcher New 3DS CIA e ROM',
    es: 'Parcheador New 3DS CIA y ROM',
    ja: 'New 3DS CIA・ROM パッチャー',
  },
  'volume 2 · national pokédex': {
    fr: 'Volume 2 · Pokédex National',
    it: 'Volume 2 · Pokédex Nazionale',
    es: 'Volumen 2 · Pokédex Nacional',
    ja: '第2巻・全国図鑑',
  },

  // Profile Hub Tabs & Headers
  'trainer profile, team & companion hub': {
    fr: 'Profil Dresseur, Équipe & Compagnon',
    it: 'Profilo Allenatore, Squadra e Companion',
    es: 'Perfil de Entrenador, Equipo y Asistente',
    ja: 'トレーナープロフィール・手持ち・コンパニオン',
  },
  'trainer profile': { fr: 'Profil Dresseur', it: 'Profilo Allenatore', es: 'Perfil', ja: 'プロフィール' },
  'overview & sync': { fr: 'Aperçu & Sync', it: 'Panoramica & Sync', es: 'Resumen y Sync', ja: '概要・同期' },
  sync: { fr: 'Sync', it: 'Sync', es: 'Sync', ja: '同期' },
  'Unova Connect': { fr: 'Unova Connect', it: 'Unova Connect', es: 'Unova Connect', ja: 'Unova Connect' },
  unova: { fr: 'Unys', it: 'Unima', es: 'Teselia', ja: 'イッシュ' },
  johto: { fr: 'Johto', it: 'Johto', es: 'Johto', ja: 'ジョウト' },
  'team & coverage': {
    fr: 'Équipe & Couverture',
    it: 'Squadra e Copertura',
    es: 'Equipo y Cobertura',
    ja: '手持ち・タイプ相性',
  },
  'pc boxes (40)': { fr: 'Boîtes PC (40)', it: 'Box PC (40)', es: 'Cajas PC (40)', ja: 'PCボックス (40)' },
  'pc boxes': { fr: 'Boîtes PC', it: 'Box PC', es: 'Cajas PC', ja: 'PCボックス' },
  boxes: { fr: 'Boîtes', it: 'Box', es: 'Cajas', ja: 'ボックス' },
  'damage calc': { fr: 'Calc. Dégâts', it: 'Calc. Danni', es: 'Calc. Daño', ja: 'ダメージ計算' },
  calc: { fr: 'Calc', it: 'Calc', es: 'Calc', ja: 'ダメ計' },
  'shiny hunt': { fr: 'Chasse Shiny', it: 'Caccia Shiny', es: 'Caza Shiny', ja: '色違い厳選' },
  shiny: { fr: 'Shiny', it: 'Shiny', es: 'Shiny', ja: '色違い' },
  'companion tools': { fr: 'Outils Compagnon', it: 'Strumenti', es: 'Herramientas', ja: 'ツール' },
  tools: { fr: 'Outils', it: 'Strumenti', es: 'Herram.', ja: 'ツール' },
  'card png': { fr: 'Carte PNG', it: 'Scheda PNG', es: 'Tarjeta PNG', ja: 'カードPNG' },

  // Overview & Sync
  'trainer id': { fr: 'ID Dresseur', it: 'ID Allenatore', es: 'ID Entrenador', ja: 'トレーナーID' },
  'play time': { fr: 'Temps de jeu', it: 'Tempo di gioco', es: 'Tiempo de juego', ja: 'プレイ時間' },
  money: { fr: 'Argent', it: 'Soldi', es: 'Dinero', ja: 'おこづかい' },
  'difficulty / starter': {
    fr: 'Difficulté / Starter',
    it: 'Difficoltà / Starter',
    es: 'Dificultad / Inicial',
    ja: '難易度 / 御三家',
  },
  'current location': { fr: 'Lieu actuel', it: 'Posizione attuale', es: 'Ubicación actual', ja: '現在地' },
  '3ds livesync': { fr: '3DS LiveSync', it: '3DS LiveSync', es: '3DS LiveSync', ja: '3DS LiveSync' },
  offline: { fr: 'Hors ligne', it: 'Offline', es: 'Sin conexión', ja: 'オフライン' },
  online: { fr: 'En ligne', it: 'Online', es: 'En línea', ja: 'オンライン' },
  'scan 3ds qr code': {
    fr: 'Scanner le QR Code 3DS',
    it: 'Scansiona QR Code 3DS',
    es: 'Escanear código QR 3DS',
    ja: '3DS QRコードをスキャン',
  },
  'instant wireless connect via camera': {
    fr: 'Connexion sans fil instantanée par caméra',
    it: 'Connessione wireless istantanea via fotocamera',
    es: 'Conexión inalámbrica instantánea por cámara',
    ja: 'カメラで即座にワイヤレス接続',
  },
  connect: { fr: 'Connecter', it: 'Connetti', es: 'Conectar', ja: '接続' },
  disconnect: { fr: 'Déconnecter', it: 'Disconnetti', es: 'Desconectar', ja: '切断' },
  'auto-follow battles & zones': {
    fr: 'Suivi auto des combats & zones',
    it: 'Segui auto lotte e zone',
    es: 'Seguimiento auto de combates y zonas',
    ja: '戦闘・エリア自動追従',
  },
  'auto-scrolls guide & checks off progress live': {
    fr: 'Fait défiler le guide et coche la progression en direct',
    it: 'Scorre la guida e aggiorna i progressi dal vivo',
    es: 'Desplaza la guía y marca el progreso en vivo',
    ja: 'ガイドを自動スクロールし進行をリアルタイム記録',
  },
  'local save file': {
    fr: 'Fichier de sauvegarde local',
    it: 'File di salvataggio locale',
    es: 'Archivo de guardado local',
    ja: 'ローカルセーブデータ',
  },
  'no file': { fr: 'Aucun fichier', it: 'Nessun file', es: 'Sin archivo', ja: '未選択' },
  'drop your save file here': {
    fr: 'Déposez votre sauvegarde ici',
    it: 'Trascina qui il file di salvataggio',
    es: 'Arrastra tu archivo de guardado aquí',
    ja: 'セーブデータをここにドロップ',
  },
  'choose file': { fr: 'Choisir un fichier', it: 'Scegli file', es: 'Elegir archivo', ja: 'ファイルを選択' },
  '100% local in browser': {
    fr: '100% local dans le navigateur',
    it: '100% locale nel browser',
    es: '100% local en el navegador',
    ja: 'ブラウザ内で100%ローカル処理',
  },
  'auto-sync': { fr: 'Sync Auto', it: 'Sync Auto', es: 'Sincro Auto', ja: '自動同期' },
  'clear imported save': {
    fr: 'Effacer la sauvegarde',
    it: 'Cancella salvataggio',
    es: 'Borrar guardado',
    ja: '読み込みデータを消去',
  },
  'next story objective': {
    fr: 'Prochain objectif de l’histoire',
    it: 'Prossimo obiettivo storia',
    es: 'Siguiente objetivo de historia',
    ja: '次のストーリー目標',
  },
  'open chapter →': {
    fr: 'Ouvrir le chapitre →',
    it: 'Apri capitolo →',
    es: 'Abrir capítulo →',
    ja: 'チャプターを開く →',
  },
  'up next:': { fr: 'À suivre :', it: 'Prossimi:', es: 'A continuación:', ja: '次の予定:' },
  'national dex caught': {
    fr: 'Pokédex National capturé',
    it: 'Pokédex Nazionale catturati',
    es: 'Pokédex Nacional capturados',
    ja: '全国図鑑 捕獲数',
  },
  'shiny dex': { fr: 'Pokédex Shiny', it: 'Pokédex Shiny', es: 'Pokédex Shiny', ja: '色違い図鑑' },
  'verified from party & pc': {
    fr: 'Vérifié depuis Équipe & PC',
    it: 'Verificato da Squadra e PC',
    es: 'Verificado desde Equipo y PC',
    ja: '手持ち・PCから検証済み',
  },
  all: { fr: 'Tous', it: 'Tutti', es: 'Todos', ja: 'すべて' },
  caught: { fr: 'Capturés', it: 'Catturati', es: 'Capturados', ja: '捕獲済' },
  missing: { fr: 'Manquants', it: 'Mancanti', es: 'Faltantes', ja: '未捕獲' },
  'import save for bag verification': {
    fr: 'Importer une sauvegarde pour vérifier le Sac',
    it: 'Importa un salvataggio per verificare la Borsa',
    es: 'Importa un guardado para verificar la Mochila',
    ja: 'バッグ検証のためセーブを読み込み',
  },
  'bag + species verified': {
    fr: 'Sac + Espèces vérifiés',
    it: 'Borsa + Specie verificati',
    es: 'Mochila + Especies verificadas',
    ja: 'バッグ・図鑑 検証済み',
  },

  // Damage Calculator & PC Boxes & Shiny Hunt & Tools
  attacker: { fr: 'Attaquant', it: 'Attaccante', es: 'Atacante', ja: '攻撃側' },
  defender: { fr: 'Défenseur', it: 'Difensore', es: 'Defensor', ja: '防御側' },
  battlefield: { fr: 'Terrain', it: 'Campo', es: 'Campo', ja: '場の状態' },
  swap: { fr: 'Inverser', it: 'Scambia', es: 'Intercambiar', ja: '入替' },
  reset: { fr: 'Réinit.', it: 'Reset', es: 'Reiniciar', ja: 'リセット' },
  species: { fr: 'Espèce', it: 'Specie', es: 'Especie', ja: 'ポケモン' },
  move: { fr: 'Capacité', it: 'Mossa', es: 'Movimiento', ja: '技' },
  moves: { fr: 'Capacités', it: 'Mosse', es: 'Movimientos', ja: '技' },
  ability: { fr: 'Talent', it: 'Abilità', es: 'Habilidad', ja: '特性' },
  'held item': { fr: 'Objet tenu', it: 'Strumento', es: 'Objeto', ja: '持ち物' },
  item: { fr: 'Objet', it: 'Strumento', es: 'Objeto', ja: 'どうぐ' },
  nature: { fr: 'Nature', it: 'Natura', es: 'Naturaleza', ja: 'せいかく' },
  level: { fr: 'Niveau', it: 'Livello', es: 'Nivel', ja: 'レベル' },
  weather: { fr: 'Météo', it: 'Meteo', es: 'Clima', ja: '天候' },
  none: { fr: 'Aucun', it: 'Nessuno', es: 'Ninguno', ja: 'なし' },
  sun: { fr: 'Soleil', it: 'Sole', es: 'Sol', ja: 'にほんばれ' },
  rain: { fr: 'Pluie', it: 'Pioggia', es: 'Lluvia', ja: 'あめ' },
  sand: { fr: 'Sable', it: 'Sabbia', es: 'Arena', ja: 'すなあらし' },
  hail: { fr: 'Grêle', it: 'Grandine', es: 'Granizo', ja: 'あられ' },
  reflect: { fr: 'Protection', it: 'Riflesso', es: 'Reflejo', ja: 'リフレクター' },
  'light screen': { fr: 'Mur Lumière', it: 'Schermoluce', es: 'Pantalla Luz', ja: 'ひかりのかべ' },
  tailwind: { fr: 'Vent Arrière', it: 'Ventoincoda', es: 'Viento Afín', ja: 'おいかぜ' },
  'trick room': { fr: 'Distorsion', it: 'Distortozona', es: 'Espacio Raro', ja: 'トリックルーム' },
  'stealth rock': { fr: 'Piège de Roc', it: 'Levitoroccia', es: 'Trampa Rocas', ja: 'ステルスロック' },
  crit: { fr: 'Critique', it: 'Brutto Colpo', es: 'Crítico', ja: '急所' },
  burn: { fr: 'Brûlure', it: 'Scottatura', es: 'Quemadura', ja: 'やけど' },
  spread: { fr: 'Zone', it: 'Multiplo', es: 'Área', ja: '複数対象' },
  doubles: { fr: 'Duo', it: 'Doppio', es: 'Dobles', ja: 'ダブル' },
  singles: { fr: 'Solo', it: 'Singolo', es: 'Individuales', ja: 'シングル' },
  'helping hand': { fr: 'Coup d’Main', it: 'Altruismo', es: 'Refuerzo', ja: 'てだすけ' },
  gravity: { fr: 'Gravité', it: 'Gravità', es: 'Gravedad', ja: 'じゅうりょく' },
  'switch-in ai': { fr: 'IA de Switch', it: 'IA Switch', es: 'IA de Cambio', ja: '死に出しAI' },
  '16 rolls': { fr: '16 jets', it: '16 tiri', es: '16 tiradas', ja: '16乱数' },
  'select a stored pokémon': {
    fr: 'Sélectionner un Pokémon stocké',
    it: 'Seleziona un Pokémon nei Box',
    es: 'Selecciona un Pokémon guardado',
    ja: 'ボックスのポケモンを選択',
  },
  '→ attacker': { fr: '→ Attaquant', it: '→ Attaccante', es: '→ Atacante', ja: '→ 攻撃側' },
  '→ defender': { fr: '→ Défenseur', it: '→ Difensore', es: '→ Defensor', ja: '→ 防御側' },
  '+ planner': { fr: '+ Équipe', it: '+ Squadra', es: '+ Equipo', ja: '+ 編成へ' },
  'full sheet →': { fr: 'Fiche complète →', it: 'Scheda completa →', es: 'Ficha completa →', ja: '詳細 →' },
  'synced party': {
    fr: 'Équipe synchronisée',
    it: 'Squadra sincronizzata',
    es: 'Equipo sincronizado',
    ja: '同期済み手持ち',
  },
  'team planner': {
    fr: 'Planificateur d’équipe',
    it: 'Pianifica Squadra',
    es: 'Planificador de Equipo',
    ja: 'パーティ編成',
  },
  'dex zones & journal': {
    fr: 'Zones Dex & Journal',
    it: 'Zone Dex e Diario',
    es: 'Zonas Dex y Diario',
    ja: '図鑑エリア・日誌',
  },
  'pokémon comparator': {
    fr: 'Comparateur Pokémon',
    it: 'Comparatore Pokémon',
    es: 'Comparador Pokémon',
    ja: 'ポケモン比較',
  },
  'save vault & memory link': {
    fr: 'Coffre & Chronoliens',
    it: 'Archivio e Asse dei Ricordi',
    es: 'Bóveda y Nexo Recuerdo',
    ja: 'セーブ保管庫・思い出リンク',
  },

  // Table Headers & Reference Appendices
  type: { fr: 'Type', it: 'Tipo', es: 'Tipo', ja: 'タイプ' },
  cat: { fr: 'Cat.', it: 'Cat.', es: 'Cat.', ja: '分類' },
  BP: { fr: 'BP', it: 'BP', es: 'BP', ja: 'BP' },
  acc: { fr: 'Préc.', it: 'Prec.', es: 'Prec.', ja: '命中' },
  price: { fr: 'Prix', it: 'Prezzo', es: 'Precio', ja: '価格' },
  'availability / source': {
    fr: 'Disponibilité / Source',
    it: 'Disponibilità / Fonte',
    es: 'Disponibilidad / Fuente',
    ja: '入手方法・場所',
  },
  'tutor & cost': { fr: 'Maître & Coût', it: 'Insegnamosse e Costo', es: 'Tutor y Coste', ja: '教え技・必要数' },
  learners: { fr: 'Compatibles', it: 'Compatibili', es: 'Compatibles', ja: '習得可能' },
  'shard farming guide': {
    fr: 'Guide de farm des Tessons',
    it: 'Guida al farming di Cocci',
    es: 'Guía de farmeo de Partes',
    ja: 'かけら集めガイド',
  },
  'wild pokémon': { fr: 'Pokémon sauvages', it: 'Pokémon selvatici', es: 'Pokémon salvajes', ja: '野生ポケモン' },
  trainers: { fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
  'items & tms': { fr: 'Objets & CT', it: 'Strumenti e MT', es: 'Objetos y MT', ja: 'どうぐ・技マシン' },
  done: { fr: 'Fait', it: 'Fatto', es: 'Hecho', ja: '達成' },
  'jump to walkthrough →': { fr: 'Aller au guide →', it: 'Vai alla guida →', es: 'Ir a la guía →', ja: '攻略へ移動 →' },
  '100% complete': { fr: '100% terminé', it: '100% completo', es: '100% completo', ja: '100% 完了' },
  started: { fr: 'Commencé', it: 'Iniziato', es: 'Iniciado', ja: '進行中' },
  unexplored: { fr: 'Inexploré', it: 'Inesplorato', es: 'Sin explorar', ja: '未探索' },
  'click any city, route, or dungeon to inspect': {
    fr: 'Cliquez sur une ville, route ou donjon pour inspecter',
    it: 'Clicca su una città, percorso o dungeon per ispezionare',
    es: 'Haz clic en cualquier ciudad, ruta o mazmorra para inspeccionar',
    ja: '街・道路・ダンジョンをクリックして詳細を表示',
  },
  'open map pins →': {
    fr: 'Voir sur la carte →',
    it: 'Apri punti mappa →',
    es: 'Ver pines en mapa →',
    ja: 'マップピンを見る →',
  },
  'overworld items & pickups': {
    fr: 'Objets au sol',
    it: 'Strumenti sulla mappa',
    es: 'Objetos en mapa',
    ja: 'フィールドのどうぐ',
  },
  'no wild encounters recorded for this area.': {
    fr: 'Aucune rencontre sauvage dans cette zone.',
    it: 'Nessun incontro selvatico in questa zona.',
    es: 'No hay encuentros salvajes en esta zona.',
    ja: 'このエリアの野生出現はありません。',
  },
  'no trainer battles recorded for this area.': {
    fr: 'Aucun combat de Dresseur dans cette zone.',
    it: 'Nessuna lotta con Allenatori in questa zona.',
    es: 'No hay combates de Entrenadores en esta zona.',
    ja: 'このエリアのトレーナー戦はありません。',
  },
  'no tms or tracked overworld pickups in this area.': {
    fr: 'Aucune CT ou objet suivi dans cette zone.',
    it: 'Nessuna MT o strumento tracciato in questa zona.',
    es: 'No hay MT ni objetos registrados en esta zona.',
    ja: 'このエリアの技マシンや拾得アイテムはありません。',
  },
  'essential key items, evolution scrolls & game mechanics notes': {
    fr: 'Objets Rares essentiels, Rouleaux d’Évolution & Notes de Mécaniques',
    it: 'Strumenti Base essenziali, Rotoli Evoluzione e Note Meccaniche',
    es: 'Objetos Clave esenciales, Pergaminos de Evolución y Mecánicas',
    ja: '重要アイテム・進化の掛け軸・システム仕様メモ',
  },

  // 3DS & Multi-Level ROM/CIA Patcher
  'rom & new 3ds cia patcher': {
    fr: 'Patcheur ROM & New 3DS CIA',
    it: 'Patcher ROM e New 3DS CIA',
    es: 'Parcheador ROM y New 3DS CIA',
    ja: 'ROM & New 3DS CIA パッチャー',
  },
  '100% client-side · multi-level & 3-way merge · zero rom upload': {
    fr: '100 % côté client · Multi-niveaux & fusion à 3 voies · Aucun envoi de ROM',
    it: '100% lato client · Multi-livello e merge a 3 vie · Zero caricamento ROM',
    es: '100% en cliente · Multinivel y fusión a 3 vías · Sin subir ROM',
    ja: '100%クライアント処理 · マルチレベル & 3ウェイ統合 · ROMアップロード不要',
  },
  '~80 mb ram': { fr: '~80 Mo RAM', it: '~80 MB RAM', es: '~80 MB RAM', ja: 'RAM 約80 MB' },
  '3-way merge': { fr: 'Fusion à 3 voies', it: 'Merge a 3 vie', es: 'Fusión a 3 vías', ja: '3ウェイ統合' },
  'sha-256 verified': {
    fr: 'SHA-256 vérifié',
    it: 'SHA-256 verificato',
    es: 'SHA-256 verificado',
    ja: 'SHA-256 検証済',
  },
  '1. choose output build': {
    fr: '1. Choisir la version de sortie',
    it: '1. Scegli la build di output',
    es: '1. Elegir compilación de salida',
    ja: '1. 出力ビルドを選択',
  },
  '1. choose build level & format': {
    fr: '1. Choisir le niveau et le format',
    it: '1. Scegli livello e formato build',
    es: '1. Elegir nivel y formato de compilación',
    ja: '1. ビルドレベルと形式を選択',
  },
  '2. select clean .nds rom': {
    fr: '2. Sélectionner la ROM .nds propre',
    it: '2. Seleziona ROM .nds pulita',
    es: '2. Seleccionar ROM .nds limpia',
    ja: '2. クリーンな .nds ROM を選択',
  },
  '2. supply required files': {
    fr: '2. Fournir les fichiers requis',
    it: '2. Fornisci i file richiesti',
    es: '2. Proporcionar los archivos requeridos',
    ja: '2. 必要なファイルを指定',
  },
  '3. build & save': {
    fr: '3. Générer & Enregistrer',
    it: '3. Crea e Salva',
    es: '3. Generar y Guardar',
    ja: '3. ビルドして保存',
  },
  'build & save .cia': {
    fr: 'Générer & Enregistrer .cia',
    it: 'Crea e Salva .cia',
    es: 'Generar y Guardar .cia',
    ja: '.cia をビルドして保存',
  },
  'build & save .nds': {
    fr: 'Générer & Enregistrer .nds',
    it: 'Crea e Salva .nds',
    es: 'Generar y Guardar .nds',
    ja: '.nds をビルドして保存',
  },
  'choose .nds': { fr: 'Choisir .nds', it: 'Scegli .nds', es: 'Elegir .nds', ja: '.nds を選択' },
  'choose .xdelta': { fr: 'Choisir .xdelta', it: 'Scegli .xdelta', es: 'Elegir .xdelta', ja: '.xdelta を選択' },
  'replace rom': { fr: 'Remplacer la ROM', it: 'Sostituisci ROM', es: 'Reemplazar ROM', ja: 'ROMを変更' },
  replace: { fr: 'Remplacer', it: 'Sostituisci', es: 'Reemplazar', ja: '変更' },
  browse: { fr: 'Parcourir', it: 'Sfoglia', es: 'Examinar', ja: '参照' },
  'output target': { fr: 'Cible de sortie', it: 'Target output', es: 'Destino', ja: '出力ターゲット' },
  'base .nds rom': { fr: 'ROM .nds de base', it: 'ROM .nds base', es: 'ROM .nds base', ja: 'ベース .nds ROM' },
  'rom + bb2 patch': { fr: 'ROM + Patch BB2', it: 'ROM + Patch BB2', es: 'ROM + Parche BB2', ja: 'ROM + BB2パッチ' },
  'build .cia': { fr: 'Générer .cia', it: 'Crea .cia', es: 'Generar .cia', ja: '.cia ビルド' },
  'build .nds': { fr: 'Générer .nds', it: 'Crea .nds', es: 'Generar .nds', ja: '.nds ビルド' },
  'local mode': { fr: 'Mode local', it: 'Modalità locale', es: 'Modo local', ja: 'ローカルモード' },
  'patch loaded': { fr: 'Patch chargé', it: 'Patch caricata', es: 'Parche cargado', ja: 'パッチ読込済' },
  'hosted ready': { fr: 'Hébergé prêt', it: 'Pronto online', es: 'Listo en línea', ja: '配信準備完了' },
  'not hosted': { fr: 'Non hébergé', it: 'Non ospitato', es: 'No alojado', ja: '未配信' },
  'hosted release': { fr: 'Version hébergée', it: 'Release ospitata', es: 'Versión alojada', ja: '配信リリース' },
  'release not hosted yet': {
    fr: 'Version pas encore hébergée',
    it: 'Release non ancora ospitata',
    es: 'Versión aún no alojada',
    ja: 'リリース未配信',
  },
  'delta not hosted': { fr: 'Delta non hébergé', it: 'Delta non ospitato', es: 'Delta no alojado', ja: '差分未配信' },
  'verifying…': { fr: 'Vérification…', it: 'Verifica…', es: 'Verificando…', ja: '検証中…' },
  'verifying checksums…': {
    fr: 'Vérification des sommes…',
    it: 'Verifica checksum…',
    es: 'Verificando sumas…',
    ja: 'チェックサム検証中…',
  },
  'all verified': { fr: 'Tout vérifié', it: 'Tutto verificato', es: 'Todo verificado', ja: 'すべて検証済' },
  mismatch: { fr: 'Incompatibilité', it: 'Non corrisponde', es: 'No coincide', ja: '不一致' },
  'checksum mismatch': {
    fr: 'Somme de contrôle invalide',
    it: 'Checksum non corrispondente',
    es: 'Suma de comprobación distinta',
    ja: 'チェックサム不一致',
  },
  'patch checksum mismatch': {
    fr: 'Somme du patch invalide',
    it: 'Checksum patch non valido',
    es: 'Suma del parche distinta',
    ja: 'パッチのチェックサム不一致',
  },
  '1 / 2 ready': { fr: '1 / 2 prêt', it: '1 / 2 pronto', es: '1 / 2 listo', ja: '1 / 2 準備完了' },
  'awaiting files': { fr: 'Fichiers requis', it: 'In attesa di file', es: 'Esperando archivos', ja: 'ファイル待機中' },
  'awaiting inputs': {
    fr: 'En attente des fichiers',
    it: 'In attesa degli input',
    es: 'Esperando entradas',
    ja: '入力待機中',
  },
  'ready to build': { fr: 'Prêt à générer', it: 'Pronto per creare', es: 'Listo para generar', ja: 'ビルド準備完了' },
  'rom verified · add bb2 patch': {
    fr: 'ROM vérifiée · ajoutez le patch BB2',
    it: 'ROM verificata · aggiungi patch BB2',
    es: 'ROM verificada · añade el parche BB2',
    ja: 'ROM検証済 · BB2パッチを追加',
  },
  'level 1 · main vol. ii (no 3d backgrounds)': {
    fr: 'Niveau 1 · Vol. II principal (Sans fonds 3D)',
    it: 'Livello 1 · Vol. II principale (Senza sfondi 3D)',
    es: 'Nivel 1 · Vol. II principal (Sin fondos 3D)',
    ja: 'レベル1 · メインVol. II (3D背景なし)',
  },
  'level 2 · full build + 3d backgrounds': {
    fr: 'Niveau 2 · Version complète + Fonds 3D',
    it: 'Livello 2 · Build completa + Sfondi 3D',
    es: 'Nivel 2 · Compilación completa + Fondos 3D',
    ja: 'レベル2 · 完全版 + 3D背景',
  },
  'level 1 · no 3d bgs': {
    fr: 'Niveau 1 · Sans fonds 3D',
    it: 'Livello 1 · No sfondi 3D',
    es: 'Nivel 1 · Sin fondos 3D',
    ja: 'レベル1 · 3D背景なし',
  },
  'level 2 · +3d bgs': {
    fr: 'Niveau 2 · +Fonds 3D',
    it: 'Livello 2 · +Sfondi 3D',
    es: 'Nivel 2 · +Fondos 3D',
    ja: 'レベル2 · +3D背景',
  },
  'additional builds': {
    fr: 'Autres versions',
    it: 'Build aggiuntive',
    es: 'Compilaciones adicionales',
    ja: 'その他のビルド',
  },
  'loading release manifest…': {
    fr: 'Chargement du manifeste…',
    it: 'Caricamento manifest…',
    es: 'Cargando manifiesto…',
    ja: 'リリースマニフェスト読込中…',
  },
  'custom local patch': {
    fr: 'Patch local personnalisé',
    it: 'Patch locale personalizzata',
    es: 'Parche local personalizado',
    ja: 'カスタムローカルパッチ',
  },
  'custom local patch file': {
    fr: 'Fichier patch local personnalisé',
    it: 'File patch locale personalizzato',
    es: 'Archivo de parche local personalizado',
    ja: 'カスタムローカルパッチファイル',
  },
  'local delta patch file': {
    fr: 'Fichier patch delta local',
    it: 'File patch delta locale',
    es: 'Archivo de parche delta local',
    ja: 'ローカル差分パッチファイル',
  },
  'offline / local': {
    fr: 'Hors ligne / Local',
    it: 'Offline / Locale',
    es: 'Sin conexión / Local',
    ja: 'オフライン / ローカル',
  },
  '100% offline': { fr: '100 % hors ligne', it: '100% offline', es: '100% sin conexión', ja: '100% オフライン' },
  'supports .nds & .cia': {
    fr: 'Prend en charge .nds & .cia',
    it: 'Supporta .nds e .cia',
    es: 'Compatible con .nds y .cia',
    ja: '.nds / .cia 対応',
  },
  '3-way merge + bb2 patch': {
    fr: 'Fusion 3 voies + Patch BB2',
    it: 'Merge 3 vie + Patch BB2',
    es: 'Fusión 3 vías + Parche BB2',
    ja: '3ウェイ統合 + BB2パッチ',
  },
  '2-stage + bb2 patch': {
    fr: '2 étapes + Patch BB2',
    it: '2 fasi + Patch BB2',
    es: '2 pasos + Parche BB2',
    ja: '2段階 + BB2パッチ',
  },
  '3-way merge input': {
    fr: 'Entrée fusion 3 voies',
    it: 'Input merge 3 vie',
    es: 'Entrada fusión 3 vías',
    ja: '3ウェイ統合入力',
  },
  'stage 1 patch': { fr: 'Patch Étape 1', it: 'Patch Fase 1', es: 'Parche Paso 1', ja: 'ステージ1パッチ' },
  'bb2 v1.1.0 patch': {
    fr: 'Patch BB2 v1.1.0',
    it: 'Patch BB2 v1.1.0',
    es: 'Parche BB2 v1.1.0',
    ja: 'BB2 v1.1.0 パッチ',
  },
  '+ vol. ii delta': { fr: '+ Delta Vol. II', it: '+ Delta Vol. II', es: '+ Delta Vol. II', ja: '+ Vol. II差分' },
  'no-3d build': { fr: 'Build sans 3D', it: 'Build senza 3D', es: 'Build sin 3D', ja: '3Dなしビルド' },
  '3-way merge delta': {
    fr: 'Delta fusion 3 voies',
    it: 'Delta merge 3 vie',
    es: 'Delta fusión 3 vías',
    ja: '3ウェイ統合差分',
  },
  'full vol. ii + 3d bgs': {
    fr: 'Vol. II complet + Fonds 3D',
    it: 'Vol. II completo + Sfondi 3D',
    es: 'Vol. II completo + Fondos 3D',
    ja: '完全版Vol. II + 3D背景',
  },
  'use custom local patch →': {
    fr: 'Utiliser un patch local →',
    it: 'Usa patch locale →',
    es: 'Usar parche local →',
    ja: 'ローカルパッチを使用 →',
  },
  'get official patch': {
    fr: 'Obtenir le patch officiel',
    it: 'Ottieni patch ufficiale',
    es: 'Obtener parche oficial',
    ja: '公式パッチを入手',
  },
  'boundless black 2 download': {
    fr: 'Télécharger Boundless Black 2',
    it: 'Download Boundless Black 2',
    es: 'Descargar Boundless Black 2',
    ja: 'Boundless Black 2 ダウンロード',
  },
  'output filename': {
    fr: 'Nom du fichier de sortie',
    it: 'Nome file di output',
    es: 'Nombre de archivo de salida',
    ja: '出力ファイル名',
  },
  'output sha-256': { fr: 'SHA-256 de sortie', it: 'SHA-256 di output', es: 'SHA-256 de salida', ja: '出力 SHA-256' },
  'download again': {
    fr: 'Télécharger à nouveau',
    it: 'Scarica di nuovo',
    es: 'Descargar de nuevo',
    ja: '再ダウンロード',
  },
  '1. play on ds / emulator': {
    fr: '1. Jouer sur DS / Émulateur',
    it: '1. Gioca su DS / Emulatore',
    es: '1. Jugar en DS / Emulador',
    ja: '1. DS / エミュレータでプレイ',
  },
  '1. install via fbi': {
    fr: '1. Installer via FBI',
    it: '1. Installa tramite FBI',
    es: '1. Instalar con FBI',
    ja: '1. FBI でインストール',
  },
  '2. exact 1 mib save parity': {
    fr: '2. Parité exacte des sauvegardes 1 Mio',
    it: '2. Parità esatta salvataggi 1 MiB',
    es: '2. Paridad exacta de guardados 1 MiB',
    ja: '2. 1 MiB セーブ完全互換',
  },
  '3. desktop cli alternative': {
    fr: '3. Alternative CLI sur ordinateur',
    it: '3. Alternativa CLI su desktop',
    es: '3. Alternativa CLI de escritorio',
    ja: '3. PC向け CLI 代替手順',
  },
  'open trainer profile & livesync →': {
    fr: 'Ouvrir Profil Dresseur & LiveSync →',
    it: 'Apri Profilo Allenatore e LiveSync →',
    es: 'Abrir Perfil y LiveSync →',
    ja: 'トレーナープロフィール・同期を開く →',
  },
  'RFC 3284 VCDIFF decoder runs locally in a dedicated web worker  -  zero bytes ever uploaded.': {
    fr: 'Le décodeur VCDIFF RFC 3284 s’exécute localement dans un Web Worker dédié  -  zéro octet envoyé.',
    it: 'Il decoder VCDIFF RFC 3284 gira in locale in un Web Worker dedicato  -  zero byte caricati.',
    es: 'El decodificador VCDIFF RFC 3284 se ejecuta localmente en un Web Worker dedicado  -  nunca se suben datos.',
    ja: 'RFC 3284 VCDIFFデコーダが専用Web Workerでローカル実行されます  -  ファイル送信は一切ありません。',
  },
  'streams directly to disk via file system access api (~80 mb peak ram).': {
    fr: 'Écrit directement sur le disque via l’API File System Access (~80 Mo de RAM max).',
    it: 'Scrive direttamente su disco tramite File System Access API (~80 MB di RAM max).',
    es: 'Escribe directamente al disco mediante File System Access API (~80 MB de RAM máx.).',
    ja: 'File System Access API でディスクへ直接ストリーム出力します (最大RAM 約80 MB)。',
  },
  'streams into disk-backed opfs storage, then triggers a browser download (~80 mb peak ram).': {
    fr: 'Écrit dans le stockage OPFS sur disque, puis lance un téléchargement (~80 Mo de RAM max).',
    it: 'Scrive nello storage OPFS su disco, poi avvia il download dal browser (~80 MB di RAM max).',
    es: 'Escribe en el almacenamiento OPFS en disco y luego inicia la descarga (~80 MB de RAM máx.).',
    ja: 'ディスク上のOPFSにストリーム保存した後、ブラウザダウンロードを開始します (最大RAM 約80 MB)。',
  },
  'trimmed dumps auto-padded to 512 mb · processed locally': {
    fr: 'Les dumps tronqués sont complétés automatiquement à 512 Mo · Traitement local',
    it: 'I dump trimmati vengono riempiti automaticamente a 512 MB · Elaborato in locale',
    es: 'Las ROM recortadas se rellenan automáticamente a 512 MB · Procesado localmente',
    ja: 'トリム済みROMは512 MBへ自動パディング · ローカル処理',
  },
  'hosted release chunks are not uploaded to cdn yet  -  switch to custom local patch file to apply a local .vcdiff.gz / .xdelta patch.':
    {
      fr: 'Les blocs hébergés ne sont pas encore sur le CDN  -  passez à Fichier patch local personnalisé pour appliquer un patch .vcdiff.gz / .xdelta local.',
      it: 'I pacchetti online non sono ancora sul CDN  -  passa a File patch locale personalizzato per applicare una patch .vcdiff.gz / .xdelta locale.',
      es: 'Los archivos en línea aún no están en el CDN  -  cambia a Archivo de parche local personalizado para aplicar un parche .vcdiff.gz / .xdelta local.',
      ja: '配信用チャンクはまだCDNに公開されていません  -  カスタムローカルパッチファイルに切り替えてローカルの .vcdiff.gz / .xdelta を適用してください。',
    },
  'drop or browse for a local .vcdiff.gz or .xdelta patch file in step 2 to enable building.': {
    fr: 'Déposez ou choisissez un patch local .vcdiff.gz ou .xdelta à l’étape 2 pour activer la génération.',
    it: 'Trascina o seleziona una patch locale .vcdiff.gz o .xdelta al passaggio 2 per abilitare la build.',
    es: 'Arrastra o selecciona un parche local .vcdiff.gz o .xdelta en el paso 2 para habilitar la compilación.',
    ja: 'ステップ2でローカルの .vcdiff.gz または .xdelta パッチを指定するとビルドできます。',
  },
  'resolve the rom error in step 2 before building.': {
    fr: 'Résolvez l’erreur de ROM à l’étape 2 avant de générer.',
    it: 'Risolvi l’errore della ROM al passaggio 2 prima di procedere.',
    es: 'Resuelve el error de la ROM en el paso 2 antes de compilar.',
    ja: 'ビルド前にステップ2のROMエラーを解消してください。',
  },
  'verifying your .nds rom checksum…': {
    fr: 'Vérification de la somme de contrôle de votre ROM .nds…',
    it: 'Verifica del checksum della ROM .nds in corso…',
    es: 'Verificando la suma de comprobación de tu ROM .nds…',
    ja: '.nds ROM のチェックサムを検証中…',
  },
  'patching cancelled.': {
    fr: 'Patch annulé.',
    it: 'Patch annullata.',
    es: 'Parcheo cancelado.',
    ja: 'パッチ処理をキャンセルしました。',
  },
  'preparing 3-way merge stream...': {
    fr: 'Préparation du flux de fusion à 3 voies…',
    it: 'Preparazione flusso merge a 3 vie…',
    es: 'Preparando flujo de fusión a 3 vías…',
    ja: '3ウェイ統合ストリームを準備中…',
  },
  'reading local patch...': {
    fr: 'Lecture du patch local…',
    it: 'Lettura della patch locale…',
    es: 'Leyendo parche local…',
    ja: 'ローカルパッチを読み込み中…',
  },
  'connecting to patch stream...': {
    fr: 'Connexion au flux de patch…',
    it: 'Connessione al flusso patch…',
    es: 'Conectando al flujo del parche…',
    ja: 'パッチストリームに接続中…',
  },
  'custom local patch mode still allows building if your patch targets this rom.': {
    fr: 'Le mode Patch local personnalisé permet toujours de générer si votre patch cible cette ROM.',
    it: 'La modalità Patch locale consente comunque di procedere se la patch è per questa ROM.',
    es: 'El modo Parche local permite compilar si tu parche está hecho para esta ROM.',
    ja: 'このROMを対象とするパッチであれば、カスタムローカルパッチモードでビルド可能です。',
  },
  'hosted release patching requires the matching base rom for this build level.': {
    fr: 'Le patch hébergé nécessite la ROM de base correspondant à ce niveau de build.',
    it: 'La patch online richiede la ROM base corrispondente a questo livello di build.',
    es: 'El parche alojado requiere la ROM base correspondiente a este nivel.',
    ja: '配信ビルドを適用するには、このビルドレベルに対応するベースROMが必要です。',
  },

  // Trainer Dossier Modal, Modals, LiveSyncBar & PWA FABs
  'full team →': { fr: 'Équipe complète →', it: 'Squadra completa →', es: 'Equipo completo →', ja: '手持ち全体 →' },
  'route map': { fr: 'Carte de zone', it: 'Mappa percorso', es: 'Mapa de ruta', ja: 'エリアマップ' },
  'mega ace': { fr: 'Méga As', it: 'Mega Asso', es: 'Mega As', ja: 'メガ切札' },
  '★ ace': { fr: '★ As', it: '★ Asso', es: '★ As', ja: '★ 切り札' },
  'mega evo': { fr: 'Méga-Évo', it: 'Megaevoluzione', es: 'Megaevolución', ja: 'メガシンカ' },
  viewing: { fr: 'Affiché', it: 'In vista', es: 'Viendo', ja: '表示中' },
  lead: { fr: 'MENEUR', it: 'LEAD', es: 'LÍDER', ja: '先発' },
  weak: { fr: 'Faiblesses', it: 'Debolezze', es: 'Debilidades', ja: '弱点' },
  'no direct weaknesses': {
    fr: 'Aucune faiblesse directe',
    it: 'Nessuna debolezza diretta',
    es: 'Sin debilidades directas',
    ja: '弱点なし',
  },
  'team weaknesses': {
    fr: 'Faiblesses de l’équipe',
    it: 'Debolezze della squadra',
    es: 'Debilidades del equipo',
    ja: 'パーティ弱点',
  },
  'balanced coverage  -  no shared weaknesses': {
    fr: 'Couverture équilibrée  -  aucune faiblesse partagée',
    it: 'Copertura bilanciata  -  nessuna debolezza comune',
    es: 'Cobertura equilibrada  -  sin debilidades compartidas',
    ja: 'バランス良好  -  共通の弱点なし',
  },
  moveset: { fr: 'Capacités', it: 'Mosse', es: 'Movimientos', ja: '技構成' },
  pwr: { fr: 'Puis.', it: 'Pot.', es: 'Pot.', ja: '威力' },
  'top spe': { fr: 'Vit. max', it: 'Vel. max', es: 'Vel. máx.', ja: '最速' },
  'avg bst': { fr: 'BST moy.', it: 'BST med.', es: 'BST prom.', ja: '平均種族値' },
  single: { fr: 'Solo', it: 'Singolo', es: 'Individual', ja: 'シングル' },
  double: { fr: 'Duo', it: 'Doppio', es: 'Doble', ja: 'ダブル' },
  triple: { fr: 'Trio', it: 'Triplo', es: 'Triple', ja: 'トリプル' },
  rotation: { fr: 'Rotation', it: 'A Rotazione', es: 'Rotatorio', ja: 'ローテーション' },
  'click any pokémon, ability, held item, or move to inspect full details': {
    fr: 'Cliquez sur un Pokémon, Talent, Objet ou Capacité pour voir les détails complets',
    it: 'Clicca su qualsiasi Pokémon, Abilità, Strumento o Mossa per i dettagli completi',
    es: 'Haz clic en cualquier Pokémon, Habilidad, Objeto o Movimiento para ver todos los detalles',
    ja: 'ポケモン・特性・持ち物・技をクリックして詳細を表示',
  },
  encyclopedia: { fr: 'ENCYCLOPÉDIE', it: 'ENCICLOPEDIA', es: 'ENCICLOPEDIA', ja: '百科事典' },
  details: { fr: 'Détails', it: 'Dettagli', es: 'Detalles', ja: '詳細' },
  'map zoom': { fr: 'Zoom Carte', it: 'Zoom Mappa', es: 'Zoom del Mapa', ja: 'マップ拡大' },
  fit: { fr: 'Ajuster', it: 'Adatta', es: 'Ajustar', ja: '全体' },
  labels: { fr: 'Repères', it: 'Etichette', es: 'Etiquetas', ja: 'ラベル' },
  connected: { fr: 'Connecté', it: 'Connesso', es: 'Conectado', ja: '接続中' },
  'auto-follow: on': { fr: 'Suivi auto : ON', it: 'Segui auto: ON', es: 'Auto-seguimiento: ON', ja: '自動追従: ON' },
  'auto-follow: off': {
    fr: 'Suivi auto : OFF',
    it: 'Segui auto: OFF',
    es: 'Auto-seguimiento: OFF',
    ja: '自動追従: OFF',
  },
  zone: { fr: 'Zone', it: 'Zona', es: 'Zona', ja: 'エリア' },
  'current battle': { fr: 'Combat en cours', it: 'Lotta attuale', es: 'Combate actual', ja: '現在の戦闘' },
  profile: { fr: 'Profil', it: 'Profilo', es: 'Perfil', ja: 'プロフィール' },
  install: { fr: 'Installer', it: 'Installa', es: 'Instalar', ja: 'インストール' },
  'update ready': { fr: 'Mise à jour prête', it: 'Aggiornamento pronto', es: 'Actualización lista', ja: '更新可能' },

  // Common Actions & Placeholders
  'item & treasure directory': {
    fr: 'Répertoire des Objets & Trésors',
    it: 'Archivio Strumenti e Tesori',
    es: 'Directorio de Objetos y Tesoros',
    ja: 'どうぐ・お宝ディレクトリ',
  },
  shops: { fr: 'Boutiques', it: 'Negozi', es: 'Tiendas', ja: 'ショップ' },
  pickups: { fr: 'Objets au sol', it: 'Raccolti', es: 'Objetos en mapa', ja: '拾得場所' },
  'gifts & events': {
    fr: 'Cadeaux & Événements',
    it: 'Regali ed Eventi',
    es: 'Regalos y Eventos',
    ja: 'ギフト・イベント',
  },
  mart: { fr: 'Boutique', it: 'Market', es: 'Tienda', ja: 'ショップ' },
  world: { fr: 'Monde', it: 'Mondo', es: 'Mundo', ja: 'フィールド' },
  hidden: { fr: 'Caché', it: 'Nascosto', es: 'Oculto', ja: '隠し' },
  grotto: { fr: 'Trouée', it: 'Radura', es: 'Claro', ja: '隠し穴' },
  pickup: { fr: 'Objet', it: 'Raccolto', es: 'Objeto', ja: '拾得' },
  gift: { fr: 'Cadeau', it: 'Regalo', es: 'Regalo', ja: 'ギフト' },
  event: { fr: 'Évén.', it: 'Evento', es: 'Evento', ja: 'イベント' },
  mega: { fr: 'Méga', it: 'Mega', es: 'Mega', ja: 'メガ' },
  'where to find / buy': {
    fr: 'Où trouver / acheter',
    it: 'Dove trovare / acquistare',
    es: 'Dónde encontrar / comprar',
    ja: '入手・購入場所',
  },
  '📍 where to find / buy': {
    fr: '📍 Où trouver / acheter',
    it: '📍 Dove trovare / acquistare',
    es: '📍 Dónde encontrar / comprar',
    ja: '📍 入手・購入場所',
  },
  'filter locations…': {
    fr: 'Filtrer les lieux…',
    it: 'Filtra luoghi…',
    es: 'Filtrar ubicaciones…',
    ja: '場所を絞り込み…',
  },
  'no matching locations.': {
    fr: 'Aucun lieu correspondant.',
    it: 'Nessun luogo corrispondente.',
    es: 'Sin ubicaciones coincidentes.',
    ja: '該当する場所がありません。',
  },
  'obtained via story events, gifts, or npcs  -  check chapter checklists & maps.': {
    fr: 'Obtenu via des événements, cadeaux ou PNJ  -  consultez les listes de chapitres et les cartes.',
    it: 'Si ottiene durante la storia, come regalo o da un personaggio. Controlla gli elenchi e le mappe dei capitoli.',
    es: 'Obtenido mediante eventos de historia, regalos o PNJ  -  revisa las listas de capítulos y mapas.',
    ja: 'ストーリーイベント・ギフト・NPCから入手  -  各章のチェックリストとマップを確認してください。',
  },
  'goldenrod dept. 3f': {
    fr: 'Centre Commercial Doublonville 2e',
    it: 'Centro Comm. Fiordoropoli 2°P',
    es: 'C. C. Trigal P3',
    ja: 'コガネ百貨店 3F',
  },
  'goldenrod dept. 4f': {
    fr: 'Centre Commercial Doublonville 3e',
    it: 'Centro Comm. Fiordoropoli 3°P',
    es: 'C. C. Trigal P4',
    ja: 'コガネ百貨店 4F',
  },
  'goldenrod dept. 5f': {
    fr: 'Centre Commercial Doublonville 4e',
    it: 'Centro Comm. Fiordoropoli 4°P',
    es: 'C. C. Trigal P5',
    ja: 'コガネ百貨店 5F',
  },
  'mall nine': {
    fr: 'Centre Commercial R9',
    it: 'Centro Comm. R9',
    es: 'Centro Comercial R9',
    ja: 'ショッピングモール R9',
  },
  'PWT grounds  -  doctor': {
    fr: 'Site du PWT  -  Docteur',
    it: 'Area PWT  -  Dottore',
    es: 'Recinto PWT  -  Doctor',
    ja: 'PWT会場  -  ドクター',
  },
  'PWT grounds  -  reminder girl': {
    fr: 'Site du PWT  -  Maîtresse des Capacités',
    it: 'Area PWT  -  Ricordamosse',
    es: 'Recinto PWT  -  Recuerda-movimientos',
    ja: 'PWT会場  -  技思い出し',
  },
  locations: { fr: 'Lieux', it: 'Luoghi', es: 'Ubicaciones', ja: '入手場所' },
  'hidden ability': { fr: 'Talent Caché', it: 'Abilità Nascosta', es: 'Habilidad Oculta', ja: '隠れ特性' },
  'base stats': { fr: 'Stats de Base', it: 'Statistiche Base', es: 'Estadísticas Base', ja: '種族値' },
  learnset: { fr: 'Capacités apprises', it: 'Mosse apprese', es: 'Movimientos', ja: '覚える技' },
  evolutions: { fr: 'Évolutions', it: 'Evoluzioni', es: 'Evoluciones', ja: '進化' },
  'pokedex entry': { fr: 'Fiche Pokédex', it: 'Voce Pokédex', es: 'Entrada Pokédex', ja: '図鑑データ' },
  'herbs, incenses & tactical items': {
    fr: 'Herbes, Encens & Objets Tactiques',
    it: 'Erbe, Incensi e Strumenti Tattici',
    es: 'Hierbas, Inciensos y Objetos Tácticos',
    ja: '漢方・おこう・対戦どうぐ',
  },
  back: { fr: 'Retour', it: 'Indietro', es: 'Atrás', ja: '戻る' },
  close: { fr: 'Fermer', it: 'Chiudi', es: 'Cerrar', ja: '閉じる' },
  save: { fr: 'Enregistrer', it: 'Salva', es: 'Guardar', ja: '保存' },
  cancel: { fr: 'Annuler', it: 'Annulla', es: 'Cancelar', ja: 'キャンセル' },
  copy: { fr: 'Copier', it: 'Copia', es: 'Copiar', ja: 'コピー' },
  export: { fr: 'Exporter', it: 'Esporta', es: 'Exportar', ja: '書き出し' },
  import: { fr: 'Importer', it: 'Importa', es: 'Importar', ja: '読み込み' },
  search: { fr: 'Rechercher', it: 'Cerca', es: 'Buscar', ja: '検索' },
  'filter zone or tm…': {
    fr: 'Filtrer une zone ou CT…',
    it: 'Filtra zona o MT…',
    es: 'Filtrar zona o MT…',
    ja: 'エリア・技マシンを検索…',
  },
  'search tutor move, city, or pokémon…': {
    fr: 'Chercher une capacité, ville ou Pokémon…',
    it: 'Cerca mossa, città o Pokémon…',
    es: 'Buscar movimiento, ciudad o Pokémon…',
    ja: '技・街・ポケモンを検索…',
  },
  'filter trainer, pokémon, or held item…': {
    fr: 'Filtrer dresseur, Pokémon ou objet…',
    it: 'Filtra allenatore, Pokémon o strumento…',
    es: 'Filtrar entrenador, Pokémon u objeto…',
    ja: 'トレーナー・ポケモン・持ち物で絞り込み…',
  },
  'filter item or pokémon...': {
    fr: 'Filtrer objet ou Pokémon…',
    it: 'Filtra strumento o Pokémon…',
    es: 'Filtrar objeto o Pokémon…',
    ja: 'どうぐ・ポケモンで絞り込み…',
  },
  // Cover & Obsidian v2 Walkthrough Chrome
  'unova & johto · field edition': {
    fr: 'UNYS & JOHTO · ÉDITION DE TERRAIN',
    it: 'UNIMA & JOHTO · EDIZIONE DA CAMPO',
    es: 'TESELIA & JOHTO · EDICIÓN DE CAMPO',
    ja: 'イッシュ＆ジョウト · フィールド版',
  },
  'follow the walkthrough from aspertia city to mt. silver. explore route maps, find seasonal encounters, and plan your team for all 16 badges.':
    {
      fr: 'Suivez le guide de Pavonnay au Mont Argenté. Explorez les cartes des routes, trouvez les rencontres saisonnières et préparez votre équipe pour les 16 badges.',
      it: 'Segui la guida da Alisopoli al Monte Argento. Esplora le mappe dei percorsi, trova gli incontri stagionali e prepara la tua squadra per tutte e 16 le medaglie.',
      es: 'Sigue la guía desde Ciudad Engobe hasta el Monte Plateado. Explora mapas de rutas, descubre encuentros estacionales y planifica tu equipo para las 16 medallas.',
      ja: 'ヒオウギシティからシロガネやままで攻略ガイドを進めよう。ルートマップを探索し、季節ごとの出現ポケモンを見つけ、全16バッジに向けてパーティを編成しよう。',
    },
  'start guide': { fr: 'Ouvrir le guide', it: 'Avvia guida', es: 'Iniciar guía', ja: 'ガイドを開始' },
  'start walkthrough': {
    fr: 'Commencer le guide',
    it: 'Inizia la guida',
    es: 'Comenzar guía',
    ja: '攻略を始める',
  },
  'walkthrough quick shortcuts': {
    fr: 'Raccourcis rapides du guide',
    it: 'Scorciatoie rapide della guida',
    es: 'Accesos rápidos de la guía',
    ja: '攻略クイックショートカット',
  },
  'loading guide section…': {
    fr: 'Chargement de la section…',
    it: 'Caricamento della sezione…',
    es: 'Cargando sección de la guía…',
    ja: 'ガイドのセクションを読み込み中…',
  },
  'no cap': { fr: 'SANS LIMITE', it: 'SENZA LIMITE', es: 'SIN LÍMITE', ja: '上限なし' },
  'no cap · easy': {
    fr: 'SANS LIMITE · FACILE',
    it: 'SENZA LIMITE · FACILE',
    es: 'SIN LÍMITE · FÁCIL',
    ja: '上限なし · イージー',
  },
  defeated: { fr: 'Vaincu', it: 'Sconfitto', es: 'Derrotado', ja: '撃破済' },
  scouting: { fr: 'Analyse', it: 'Analisi', es: 'Análisis', ja: '偵察' },
  dossier: { fr: 'Dossier', it: 'Dossier', es: 'Dossier', ja: '詳細' },
  'dossier & lore': { fr: 'Dossier & Lore', it: 'Dossier e storia', es: 'Dossier e historia', ja: '詳細・背景' },
  'arena · briefing': { fr: 'Arène · Briefing', it: 'Arena · Briefing', es: 'Arena · Resumen', ja: '戦場・概要' },
  'reward · unlock': {
    fr: 'Récompense · Déblocage',
    it: 'Ricompensa · Sblocco',
    es: 'Recompensa · Desbloqueo',
    ja: '報酬・解放',
  },
  'speed tiers (spe)': {
    fr: 'PALIERS DE VITESSE (VIT)',
    it: 'FASCE VELOCITÀ (VEL)',
    es: 'NIVELES DE VELOCIDAD (VEL)',
    ja: '素早さライン (SPE)',
  },
  'offense & gear': {
    fr: 'ATTAQUE & ÉQUIPEMENT',
    it: 'ATTACCO E STRUMENTI',
    es: 'OFENSIVA Y EQUIPO',
    ja: '攻撃構成・持ち物',
  },
  'damage split': {
    fr: 'RÉPARTITION DES DÉGÂTS',
    it: 'RIPARTIZIONE DANNI',
    es: 'REPARTO DE DAÑO',
    ja: '物理・特殊比率',
  },
  'incoming coverage': {
    fr: 'COUVERTURE ADVERSE',
    it: 'COPERTURA AVVERSARIA',
    es: 'COBERTURA ENEMIGA',
    ja: '相手の技範囲',
  },
  'items & abilities': {
    fr: 'OBJETS & TALENTS',
    it: 'STRUMENTI E ABILITÀ',
    es: 'OBJETOS Y HABILIDADES',
    ja: '持ち物・特性',
  },
  prep: { fr: 'PRÉPA', it: 'PREP', es: 'PREP', ja: '準備' },
  'key picks': { fr: 'CHOIX CLÉS', it: 'SCELTE CHIAVE', es: 'ELECCIONES CLAVE', ja: '注目ポケモン' },
  gameplan: { fr: 'PLAN DE JEU', it: 'STRATEGIA', es: 'PLAN DE COMBATE', ja: '立ち回り' },
  'counterplay picks': {
    fr: 'CONTRES RECOMMANDÉS',
    it: 'COUNTER CONSIGLIATI',
    es: 'COUNTERS RECOMENDADOS',
    ja: '対策おすすめ',
  },
  'battle profile & gameplan': {
    fr: 'Profil de combat & Stratégie',
    it: 'Profilo lotta e strategia',
    es: 'Perfil de combate y estrategia',
    ja: 'バトル構成・攻略プラン',
  },
  'battle progression': {
    fr: 'Progression de combat',
    it: 'Progressione lotta',
    es: 'Progreso de combate',
    ja: 'バトル進行',
  },
  'special battle': { fr: 'Combat spécial', it: 'Lotta speciale', es: 'Combate especial', ja: 'スペシャルバトル' },
  'boundless encounter': {
    fr: 'RENCONTRE BOUNDLESS',
    it: 'INCONTRO BOUNDLESS',
    es: 'ENCUENTRO BOUNDLESS',
    ja: 'バウンドレス・イベント戦',
  },
  'kanto cameo': { fr: 'CAMÉO KANTO', it: 'CAMEO KANTO', es: 'CAMEO KANTO', ja: 'カントーゲスト' },
  'johto cameo': { fr: 'CAMÉO JOHTO', it: 'CAMEO JOHTO', es: 'CAMEO JOHTO', ja: 'ジョウトゲスト' },
  'hoenn cameo': { fr: 'CAMÉO HOENN', it: 'CAMEO HOENN', es: 'CAMEO HOENN', ja: 'ホウエンゲスト' },
  'sinnoh cameo': { fr: 'CAMÉO SINNOH', it: 'CAMEO SINNOH', es: 'CAMEO SINNOH', ja: 'シンオウゲスト' },
  'kalos cameo': { fr: 'CAMÉO KALOS', it: 'CAMEO KALOS', es: 'CAMEO KALOS', ja: 'カロスゲスト' },
  'alola cameo': { fr: 'CAMÉO ALOLA', it: 'CAMEO ALOLA', es: 'CAMEO ALOLA', ja: 'アローラゲスト' },
  'galar cameo': { fr: 'CAMÉO GALAR', it: 'CAMEO GALAR', es: 'CAMEO GALAR', ja: 'ガラルゲスト' },
  'paldea cameo': { fr: 'CAMÉO PALDEA', it: 'CAMEO PALDEA', es: 'CAMEO PALDEA', ja: 'パルデアゲスト' },
  'unova cameo': { fr: 'CAMÉO UNYS', it: 'CAMEO UNIMA', es: 'CAMEO TESELIA', ja: 'イッシュゲスト' },
  'story event': { fr: 'ÉVÉNEMENT HISTOIRE', it: 'EVENTO STORIA', es: 'EVENTO DE HISTORIA', ja: 'ストーリーイベント' },
  'mega stone': { fr: 'MÉGA-GEMME', it: 'MEGAPIETRA', es: 'MEGAPEDRA', ja: 'メガストーン' },
  'legendary climax': {
    fr: 'SOMMET LÉGENDAIRE',
    it: 'CLIMAX LEGGENDARIO',
    es: 'CLÍMAX LEGENDARIO',
    ja: '伝説イベント',
  },
  'stats & moves': { fr: 'STATS & CAPACITÉS', it: 'STATS E MOSSE', es: 'STATS Y MOVS', ja: '種族値・技構成' },
  'switch your starter above to inspect their matching teams.': {
    fr: 'Changez votre starter ci-dessus pour voir leurs équipes correspondantes.',
    it: 'Cambia il tuo starter qui sopra per vedere le loro squadre corrispondenti.',
    es: 'Cambia tu inicial arriba para ver sus equipos correspondientes.',
    ja: '上で最初のパートナーを切り替えると対応するパーティを確認できます。',
  },
  'switch your starter above to inspect the matching team branch.': {
    fr: 'Changez votre starter ci-dessus pour voir la variante d’équipe correspondante.',
    it: 'Cambia il tuo starter qui sopra per vedere la variante della squadra corrispondente.',
    es: 'Cambia tu inicial arriba para ver la variante de equipo correspondiente.',
    ja: '上で最初のパートナーを切り替えると対応する分岐パーティを確認できます。',
  },
  'zoom map': { fr: 'Agrandir la carte', it: 'Ingrandisci mappa', es: 'Ampliar mapa', ja: 'マップを拡大' },
  'interior map': { fr: 'Carte intérieure', it: 'Mappa interna', es: 'Mapa interior', ja: '屋内マップ' },
  'open interior map': {
    fr: 'Ouvrir la carte intérieure',
    it: 'Apri mappa interna',
    es: 'Abrir mapa interior',
    ja: '屋内マップを開く',
  },
  'gym leader': { fr: 'Champion d’Arène', it: 'Capopalestra', es: 'Líder de Gimnasio', ja: 'ジムリーダー' },
  'choose 1': { fr: 'Choisissez-en 1', it: 'Scegline 1', es: 'Elige 1', ja: '1匹選択' },
  'acc.': { fr: 'Préc.', it: 'Prec.', es: 'Prec.', ja: '命中' },
  lobby: { fr: 'Hall', it: 'Ingresso', es: 'Vestíbulo', ja: 'ロビー' },
  bag: { fr: 'Sac', it: 'Borsa', es: 'Mochila', ja: 'バッグ' },
  'key items': { fr: 'Objets Rares', it: 'Strumenti Base', es: 'Objetos Clave', ja: 'たいせつなもの' },
  'bag · key items': {
    fr: 'Sac · Objets Rares',
    it: 'Borsa · Strumenti Base',
    es: 'Mochila · Objetos Clave',
    ja: 'バッグ · たいせつなもの',
  },
  'x · bag': { fr: 'X · SAC', it: 'X · BORSA', es: 'X · MOCHILA', ja: 'X · バッグ' },
  'bag auto-sort': {
    fr: 'TRI AUTO DU SAC',
    it: 'ORDINA BORSA AUTO',
    es: 'AUTO-ORDEN MOCHILA',
    ja: 'バッグ自動並び替え',
  },
  'moveset & team': {
    fr: 'CAPACITÉS & ÉQUIPE',
    it: 'MOSSE E SQUADRA',
    es: 'MOVIMIENTOS Y EQUIPO',
    ja: '技構成・パーティ',
  },
  '1v1 mirror test': { fr: 'Duel miroir 1v1', it: 'Sfida speculare 1v1', es: 'Duelo espejo 1v1', ja: '1対1ミラー戦' },
  'which unova starter did you pick?': {
    fr: 'Quel starter d’Unys avez-vous choisi ?',
    it: 'Quale starter di Unima hai scelto?',
    es: '¿Qué inicial de Teselia elegiste?',
    ja: '最初のパートナーにどのポケモンを選びましたか？',
  },
  'pick your starter once to reveal the exact opposing team and counterplay across every rival battle in the guide.': {
    fr: 'Choisissez votre starter une seule fois pour révéler l’équipe adverse exacte et les contres de chaque combat contre le rival dans le guide.',
    it: 'Scegli il tuo starter una sola volta per mostrare la squadra avversaria esatta e i counter in ogni lotta con il rivale nella guida.',
    es: 'Elige tu inicial una vez para revelar el equipo rival exacto y la estrategia en cada combate contra tu rival de la guía.',
    ja: '最初のパートナーを一度選ぶと、ガイド内のすべてのライバル戦の相手パーティと対策が自動で表示されます。',
  },
  'supply files': { fr: 'Fournir les fichiers', it: 'Fornisci i file', es: 'Aportar archivos', ja: 'ファイルを指定' },
};

type NonEnGuideLang = Exclude<GuideLang, 'en'>;

const PATTERN_FMT: {
  readonly chapter: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly appendix: Readonly<Record<NonEnGuideLang, (x: string) => string>>;
  readonly trainers: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly earned: Readonly<Record<NonEnGuideLang, (a: string, b: string) => string>>;
  readonly arcs: Readonly<Record<NonEnGuideLang, (a: string, b: string) => string>>;
  readonly all: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly special: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly unova: Readonly<Record<NonEnGuideLang, string>>;
  readonly unovaLeague: Readonly<Record<NonEnGuideLang, string>>;
  readonly johtoLeague: Readonly<Record<NonEnGuideLang, string>>;
  readonly locations: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly moves: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly levelCap: Readonly<Record<NonEnGuideLang, (lv: string) => string>>;
  readonly synced: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly switchLevel: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
  readonly building: Readonly<Record<NonEnGuideLang, (pct: string) => string>>;
  readonly complete: Readonly<Record<NonEnGuideLang, (sz: string) => string>>;
  readonly output: Readonly<Record<NonEnGuideLang, string>>;
  readonly black2: Readonly<Record<NonEnGuideLang, string>>;
  readonly verifiedVerb: Readonly<Record<NonEnGuideLang, string>>;
  readonly trimmedSuffix: Readonly<Record<NonEnGuideLang, string>>;
  readonly baseRomStep: Readonly<Record<NonEnGuideLang, (step: string) => string>>;
  readonly boundlessPatchStep: Readonly<Record<NonEnGuideLang, (step: string) => string>>;
  readonly trainerDossierHeader: Readonly<Record<NonEnGuideLang, string>>;
  readonly stage: Readonly<Record<NonEnGuideLang, (n: string) => string>>;
} = {
  chapter: {
    fr: (n) => `Chapitre ${n}`,
    it: (n) => `Capitolo ${n}`,
    es: (n) => `Capítulo ${n}`,
    ja: (n) => `第${n}章`,
  },
  appendix: {
    fr: (x) => `Annexe ${x}`,
    it: (x) => `Appendice ${x}`,
    es: (x) => `Apéndice ${x}`,
    ja: (x) => `付録 ${x}`,
  },
  trainers: {
    fr: (n) => `${n} Dresseurs`,
    it: (n) => `${n} Allenatori`,
    es: (n) => `${n} Entrenadores`,
    ja: (n) => `トレーナー ${n}人`,
  },
  earned: {
    fr: (a, b) => `${a} / ${b} obtenus`,
    it: (a, b) => `${a} / ${b} ottenute`,
    es: (a, b) => `${a} / ${b} obtenidas`,
    ja: (a, b) => `${a} / ${b} 獲得`,
  },
  arcs: {
    fr: (a, b) => `${a}/${b} Arcs`,
    it: (a, b) => `${a}/${b} Archi`,
    es: (a, b) => `${a}/${b} Arcos`,
    ja: (a, b) => `${a}/${b} 章進行`,
  },
  all: {
    fr: (n) => `Tous (${n})`,
    it: (n) => `Tutti (${n})`,
    es: (n) => `Todos (${n})`,
    ja: (n) => `すべて (${n})`,
  },
  special: {
    fr: (n) => `Spécial (${n})`,
    it: (n) => `Speciali (${n})`,
    es: (n) => `Especial (${n})`,
    ja: (n) => `特別 (${n})`,
  },
  unova: { fr: 'Unys', it: 'Unima', es: 'Teselia', ja: 'イッシュ' },
  unovaLeague: { fr: 'Ligue d’Unys', it: 'Lega di Unima', es: 'Liga de Teselia', ja: 'イッシュリーグ' },
  johtoLeague: { fr: 'Ligue de Johto', it: 'Lega di Johto', es: 'Liga de Johto', ja: 'ジョウトリーグ' },
  locations: {
    fr: (n) => `${n} Lieu${n === '1' ? '' : 'x'}`,
    it: (n) => `${n} Luog${n === '1' ? 'o' : 'hi'}`,
    es: (n) => `${n} Ubicaci${n === '1' ? 'ón' : 'ones'}`,
    ja: (n) => `${n}か所`,
  },
  moves: {
    fr: (n) => `${n} Capacités`,
    it: (n) => `${n} Mosse`,
    es: (n) => `${n} Movimientos`,
    ja: (n) => `技 ${n}種`,
  },
  levelCap: {
    fr: (lv) => `Limite Niv. ${lv}`,
    it: (lv) => `Limite Lv ${lv}`,
    es: (lv) => `Límite Nv. ${lv}`,
    ja: (lv) => `レベル上限 Lv.${lv}`,
  },
  synced: {
    fr: (n) => `✓ ${n} synchronisés`,
    it: (n) => `✓ ${n} sincronizzati`,
    es: (n) => `✓ ${n} sincronizados`,
    ja: (n) => `✓ ${n}件 同期済`,
  },
  switchLevel: {
    fr: (n) => `Passer au Niveau ${n} →`,
    it: (n) => `Passa al Livello ${n} →`,
    es: (n) => `Cambiar a Nivel ${n} →`,
    ja: (n) => `レベル${n}へ切替 →`,
  },
  building: {
    fr: (pct) => `Génération ${pct} %`,
    it: (pct) => `Creazione ${pct}%`,
    es: (pct) => `Generando ${pct}%`,
    ja: (pct) => `ビルド中 ${pct}%`,
  },
  complete: {
    fr: (sz) => `Terminé · ${sz}`,
    it: (sz) => `Completato · ${sz}`,
    es: (sz) => `Completado · ${sz}`,
    ja: (sz) => `完了 · ${sz}`,
  },
  output: { fr: 'Sortie', it: 'Output', es: 'Salida', ja: '出力' },
  black2: { fr: 'Noir 2', it: 'Nero 2', es: 'Negro 2', ja: 'ブラック2' },
  verifiedVerb: { fr: 'Vérifié :', it: 'Verificato:', es: 'Verificado:', ja: '検証済:' },
  trimmedSuffix: {
    fr: ' (Complété auto)',
    it: ' (Auto-padded)',
    es: ' (Relleno auto)',
    ja: ' (自動パディング)',
  },
  baseRomStep: {
    fr: (step) => `${step}. ROM Pokémon Noir 2 de base`,
    it: (step) => `${step}. ROM base Pokémon Nero 2`,
    es: (step) => `${step}. ROM base Pokémon Negro 2`,
    ja: (step) => `${step}. ベース ポケットモンスター ブラック2 ROM`,
  },
  boundlessPatchStep: {
    fr: (step) => `${step}. Patch Boundless Black 2 v1.1.0`,
    it: (step) => `${step}. Patch Boundless Black 2 v1.1.0`,
    es: (step) => `${step}. Parche Boundless Black 2 v1.1.0`,
    ja: (step) => `${step}. Boundless Black 2 v1.1.0 パッチ`,
  },
  trainerDossierHeader: {
    fr: 'DOSSIER DRESSEUR',
    it: 'DOSSIER ALLENATORE',
    es: 'DOSSIER ENTRENADOR',
    ja: 'トレーナー詳細',
  },
  stage: {
    fr: (n) => `ÉTAPE ${n}`,
    it: (n) => `FASE ${n}`,
    es: (n) => `ETAPA ${n}`,
    ja: (n) => `ステージ ${n}`,
  },
};

/**
 * Pattern-based instant offline translator for structured recurring game labels
 * (Chapters, Appendices, Counts, Generations, Level Caps, Badges, etc.).
 */
export function translatePattern(raw: string, lang: NonEnGuideLang): string | null {
  const s = raw.trim();

  if (!s) {
    return null;
  }

  let m: RegExpMatchArray | null;

  if ((m = /^(\d+) to (\d+)$/.exec(s))) {
    const [, start, end] = m;

    return {
      fr: `${start} à ${end}`,
      it: `${start} a ${end}`,
      es: `${start} a ${end}`,
      ja: `${start}から${end}`,
    }[lang];
  }

  if ((m = /^How the six base stats changed for (\d+) species$/.exec(s))) {
    const count = m[1];

    return {
      fr: `Évolution des six stats de base de ${count} espèces`,
      it: `Variazione delle sei statistiche di base di ${count} specie`,
      es: `Cambios en las seis estadísticas de base de ${count} especies`,
      ja: `${count}種のポケモンの六つの種族値の変化`,
    }[lang];
  }

  if ((m = /^The (\d+) rules behind Vol\. II$/.exec(s))) {
    const count = m[1];

    return {
      fr: `Les ${count} règles du Vol. II`,
      it: `Le ${count} regole del Vol. II`,
      es: `Las ${count} reglas del Vol. II`,
      ja: `Vol. IIの設計を支える${count}のルール`,
    }[lang];
  }

  // "Chapter N" or "Chapter N · ..."
  if ((m = /^Chapter\s+(\d+)$/i.exec(s))) {
    return PATTERN_FMT.chapter[lang](m[1] ?? '');
  }

  // "Appendix X"
  if ((m = /^Appendix\s+([A-Z])$/i.exec(s))) {
    return PATTERN_FMT.appendix[lang]((m[1] ?? '').toUpperCase());
  }

  // "N Trainers"
  if ((m = /^(\d+)\s+Trainers$/i.exec(s))) {
    return PATTERN_FMT.trainers[lang](m[1] ?? '');
  }

  // "N / 16 Earned"
  if ((m = /^(\d+)\s*\/\s*(\d+)\s+Earned$/i.exec(s))) {
    return PATTERN_FMT.earned[lang](m[1] ?? '', m[2] ?? '');
  }

  // "N/21 Arcs"
  if ((m = /^(\d+)\s*\/\s*(\d+)\s+Arcs$/i.exec(s))) {
    return PATTERN_FMT.arcs[lang](m[1] ?? '', m[2] ?? '');
  }

  // "All (69)"
  if ((m = /^All\s*\((\d+)\)$/i.exec(s))) {
    return PATTERN_FMT.all[lang](m[1] ?? '');
  }

  // "Special (9)"
  if ((m = /^Special\s*\((\d+)\)$/i.exec(s))) {
    return PATTERN_FMT.special[lang](m[1] ?? '');
  }

  if ((m = /^(Unova|Johto)\s*·\s*#(\d+)$/i.exec(s))) {
    const region = m[1]?.toLowerCase() === 'unova' ? PATTERN_FMT.unova[lang] : lang === 'ja' ? 'ジョウト' : 'Johto';
    return s.replace(/^(Unova|Johto)/i, region);
  }

  // "Unova (44)" / "Johto (28)"
  if ((m = /^(Unova|Johto)\s*\((\d+)\)$/i.exec(s))) {
    const reg = (m[1] ?? '').toLowerCase() === 'unova' ? PATTERN_FMT.unova[lang] : lang === 'ja' ? 'ジョウト' : 'Johto';

    return `${reg} (${m[2]})`;
  }

  // "Unova League (X/8)" / "Johto League (X/8)"
  if ((m = /^(Unova|Johto)\s+League\s*\((\d+\/\d+)\)$/i.exec(s))) {
    const isU = (m[1] ?? '').toLowerCase() === 'unova';
    const reg = isU ? PATTERN_FMT.unovaLeague[lang] : PATTERN_FMT.johtoLeague[lang];

    return `${reg} (${m[2]})`;
  }

  // "Unova Badge N" / "Johto Badge N"
  if ((m = /^(Unova|Johto)\s+Badge\s+(\d+)$/i.exec(s))) {
    const isU = (m[1] ?? '').toLowerCase() === 'unova';
    const n = m[2];

    if (lang === 'fr') {
      return `Badge ${isU ? 'Unys' : 'Johto'} ${n}`;
    }

    if (lang === 'it') {
      return `Medaglia ${isU ? 'Unima' : 'Johto'} ${n}`;
    }

    if (lang === 'es') {
      return `Medalla ${isU ? 'Teselia' : 'Johto'} ${n}`;
    }

    return `${isU ? 'イッシュ' : 'ジョウト'}バッジ ${n}`;
  }

  // "N Locations" / "1 Location"
  if ((m = /^(\d+)\s+Locations?$/i.exec(s))) {
    return PATTERN_FMT.locations[lang](m[1] ?? '');
  }

  // "N Pokémon"
  if ((m = /^(\d+)\s+Pokémon$/i.exec(s))) {
    const n = m[1];

    return lang === 'ja' ? `ポケモン ${n}匹` : `${n} Pokémon`;
  }

  // "N Moves"
  if ((m = /^(\d+)\s+Moves$/i.exec(s))) {
    return PATTERN_FMT.moves[lang](m[1] ?? '');
  }

  // "Level Cap: Lv XX" / "Cap Lv XX"
  if ((m = /^Level Cap:\s*Lv\.?\s*(\d+)$/i.exec(s))) {
    return PATTERN_FMT.levelCap[lang](m[1] ?? '');
  }

  // "(N Pokémon)"
  if ((m = /^\((\d+)\s+Pokémon\)$/i.exec(s))) {
    const n = m[1];

    return lang === 'ja' ? `（ポケモン${n}匹）` : `(${n} Pokémon)`;
  }

  // "(Ch. N)" or "(Ch. N),"
  if ((m = /^\(Ch\.\s*(\d+)\)(,?)$/i.exec(s))) {
    const [, n, comma] = m;

    if (lang === 'fr') {
      return `(Ch. ${n})${comma}`;
    }

    if (lang === 'it') {
      return `(Cap. ${n})${comma}`;
    }

    if (lang === 'es') {
      return `(Cap. ${n})${comma}`;
    }

    return `(第${n}章)${comma ? '、' : ''}`;
  }

  // "✓ N synced"
  if ((m = /^✓\s*(\d+)\s+synced$/i.exec(s))) {
    return PATTERN_FMT.synced[lang](m[1] ?? '');
  }

  // "Switch to Level N →"
  if ((m = /^Switch to Level\s+(\d+)\s*→$/i.exec(s))) {
    return PATTERN_FMT.switchLevel[lang](m[1] ?? '');
  }

  // "Building N%"
  if ((m = /^Building\s+(\d+)%$/i.exec(s))) {
    return PATTERN_FMT.building[lang](m[1] ?? '');
  }

  // "Complete · X MB"
  if ((m = /^Complete\s*·\s*(.+)$/i.exec(s))) {
    return PATTERN_FMT.complete[lang](m[1] ?? '');
  }

  // "Delta X MB" / "Output X MB"
  if ((m = /^(Delta|Output)\s+([\d.,]+\s*(?:B|KB|MB|GB))$/i.exec(s))) {
    const isOut = (m[1] ?? '').toLowerCase() === 'output';
    const lbl = isOut ? PATTERN_FMT.output[lang] : lang === 'ja' ? '差分' : 'Delta';

    return `${lbl} ${m[2]}`;
  }

  if ((m = /^Base:\s*(Black 2)\s*\(([^)]+)\)$/i.exec(s))) {
    const name = (m[1] ?? '').toLowerCase() === 'black 2' ? PATTERN_FMT.black2[lang] : m[1];
    const pfx = lang === 'ja' ? 'ベース:' : 'Base :';

    return lang === 'fr' ? `${pfx} ${name} (${m[2]})` : `${lang === 'ja' ? 'ベース' : 'Base'}: ${name} (${m[2]})`;
  }

  // "Verified <Name>" / "Verified <Name> (Trimmed Auto-Padded)"
  if (
    (m = /^Verified\s+(.+?)(?:\s+\(Trimmed Auto-Padded\))?$/i.exec(s)) &&
    !/^\(Trimmed Auto-Padded\)$/i.test(m[1] ?? '')
  ) {
    const trimmed = /\(Trimmed Auto-Padded\)$/i.test(s);
    const what = (m[1] ?? '').trim();
    const verb = PATTERN_FMT.verifiedVerb[lang];
    const suf = trimmed ? PATTERN_FMT.trimmedSuffix[lang] : '';

    return `${verb} ${what}${suf}`;
  }

  if ((m = /^(2[AB])\.\s*(.+)$/i.exec(s))) {
    const step = (m[1] ?? '').toUpperCase();
    const rest = (m[2] ?? '').trim();

    if (/^Base Pokémon Black 2 ROM$/i.test(rest)) {
      return PATTERN_FMT.baseRomStep[lang](step);
    }

    if (/^Boundless Black 2 v1\.1\.0 Patch$/i.test(rest)) {
      return PATTERN_FMT.boundlessPatchStep[lang](step);
    }
  }

  // "TRAINER DOSSIER · CHAPTER N · SINGLE BATTLE"
  if ((m = /^TRAINER DOSSIER(?:\s*·\s*(.+?))?\s*·\s*(SINGLE|DOUBLE|TRIPLE|ROTATION)\s+BATTLE$/i.exec(s))) {
    const chRaw = m[1]?.trim() || '';
    const chTr = chRaw ? translatePattern(chRaw, lang) || chRaw : '';
    const fmt = (m[2] ?? '').toLowerCase();
    const hdr = PATTERN_FMT.trainerDossierHeader[lang];

    const fmtMap: Record<string, Record<NonEnGuideLang, string>> = {
      single: { fr: 'COMBAT SOLO', it: 'LOTTA IN SINGOLO', es: 'COMBATE INDIVIDUAL', ja: 'シングルバトル' },
      double: { fr: 'COMBAT DUO', it: 'LOTTA IN DOPPIO', es: 'COMBATE DOBLE', ja: 'ダブルバトル' },
      triple: { fr: 'COMBAT TRIO', it: 'LOTTA IN TRIPLO', es: 'COMBATE TRIPLE', ja: 'トリプルバトル' },
      rotation: { fr: 'COMBAT ROTATION', it: 'LOTTA A ROTAZIONE', es: 'COMBATE ROTATORIO', ja: 'ローテーションバトル' },
    };

    const fmtTr = fmtMap[fmt]?.[lang] || m[2];

    return chTr ? `${hdr} · ${chTr} · ${fmtTr}` : `${hdr} · ${fmtTr}`;
  }

  // "STAGE 5.4"
  if ((m = /^STAGE\s+([\d.]+)$/i.exec(s))) {
    return PATTERN_FMT.stage[lang](m[1] ?? '');
  }

  // "+Atk / −SpA" or "+Atk / −SpA · 1010"
  if ((m = /^\+(HP|Atk|Def|SpA|SpD|Spe)\s*\/\s*[−-](HP|Atk|Def|SpA|SpD|Spe)(?:\s*·\s*(\d+))?$/.exec(s))) {
    const statMap: Record<string, Record<Exclude<GuideLang, 'en'>, string>> = {
      HP: { fr: 'PV', it: 'PS', es: 'PS', ja: 'HP' },
      Atk: { fr: 'Atq', it: 'Atk', es: 'Atq', ja: '攻撃' },
      Def: { fr: 'Déf', it: 'Dif', es: 'Def', ja: '防御' },
      SpA: { fr: 'Atq.Spé', it: 'Att.Sp', es: 'At.Esp', ja: '特攻' },
      SpD: { fr: 'Déf.Spé', it: 'Dif.Sp', es: 'Def.Esp', ja: '特防' },
      Spe: { fr: 'Vit', it: 'Vel', es: 'Vel', ja: '素早さ' },
    };

    const up = statMap[m[1] ?? '']?.[lang] || (m[1] ?? '');
    const dn = statMap[m[2] ?? '']?.[lang] || (m[2] ?? '');

    return m[3] ? `+${up} / −${dn} · ${m[3]}` : `+${up} / −${dn}`;
  }

  // Obsidian v2 difficulty caps & pills: "NORMAL 13", "CHALLENGE 18", "EASY 19", "CAP LV 18 · CHALLENGE"
  const diffLblMap: Readonly<Record<'easy' | 'normal' | 'challenge', Record<NonEnGuideLang, string>>> = {
    easy: { fr: 'FACILE', it: 'FACILE', es: 'FÁCIL', ja: 'イージー' },
    normal: { fr: 'NORMAL', it: 'NORMALE', es: 'NORMAL', ja: 'ノーマル' },
    challenge: { fr: 'CHALLENGE', it: 'SFIDA', es: 'DESAFÍO', ja: 'チャレンジ' },
  };
  if ((m = /^(EASY|NORMAL|CHALLENGE)\s+(\d+)$/i.exec(s))) {
    const key = (m[1] ?? '').toLowerCase() as 'easy' | 'normal' | 'challenge';
    return `${diffLblMap[key][lang]} ${m[2]}`;
  }
  if ((m = /^CAP\s+LV\.?\s*(\d+)\s*·\s*(EASY|NORMAL|CHALLENGE)$/i.exec(s))) {
    const key = (m[2] ?? '').toLowerCase() as 'easy' | 'normal' | 'challenge';
    const capPfx: Record<NonEnGuideLang, string> = {
      fr: `LIMITE NIV. ${m[1]}`,
      it: `LIMITE LV ${m[1]}`,
      es: `LÍMITE NV. ${m[1]}`,
      ja: `上限 LV ${m[1]}`,
    };
    return `${capPfx[lang]} · ${diffLblMap[key][lang]}`;
  }

  // "GYM 01"
  if ((m = /^GYM\s+(\d+)$/i.exec(s))) {
    const pfx: Record<NonEnGuideLang, string> = { fr: 'ARÈNE', it: 'PALESTRA', es: 'GIMNASIO', ja: 'ジム' };
    return `${pfx[lang]} ${m[1]}`;
  }

  // "ATLAS · #27" / "SECTOR 27 · PIXEL ATLAS"
  if ((m = /^ATLAS\s*·\s*#(\d+)$/i.exec(s))) {
    return lang === 'ja' ? `アトラス · #${m[1]}` : `ATLAS · #${m[1]}`;
  }
  if ((m = /^SECTOR\s+(\d+)\s*·\s*PIXEL ATLAS$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `SECTEUR ${m[1]} · ATLAS PIXEL`,
      it: `SETTORE ${m[1]} · ATLANTE PIXEL`,
      es: `SECTOR ${m[1]} · ATLAS PÍXEL`,
      ja: `セクター ${m[1]} · ピクセルマップ`,
    };
    return map[lang];
  }

  // "0 / 4 DONE"
  if ((m = /^(\d+)\s*\/\s*(\d+)\s+DONE$/i.exec(s))) {
    const suf: Record<NonEnGuideLang, string> = { fr: 'FAITS', it: 'FATTI', es: 'HECHOS', ja: '完了' };
    return `${m[1]} / ${m[2]} ${suf[lang]}`;
  }

  // "FASTEST · 24 SPE"
  if ((m = /^FASTEST\s*·\s*(\d+)\s*SPE$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `PLUS RAPIDE · ${m[1]} VIT`,
      it: `PIÙ VELOCE · ${m[1]} VEL`,
      es: `MÁS RÁPIDO · ${m[1]} VEL`,
      ja: `最速 · 素早さ ${m[1]}`,
    };
    return map[lang];
  }

  // "2 MONS" / "TACTICAL ROSTER · 2 MONS"
  if ((m = /^(\d+)\s+MONS?$/i.exec(s))) {
    return lang === 'ja' ? `${m[1]}匹` : `${m[1]} POKÉMON`;
  }
  if ((m = /^TACTICAL ROSTER\s*·\s*(\d+)\s+MONS?$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `ÉQUIPE TACTIQUE · ${m[1]} POKÉMON`,
      it: `SQUADRA TATTICA · ${m[1]} POKÉMON`,
      es: `EQUIPO TÁCTICO · ${m[1]} POKÉMON`,
      ja: `相手パーティ構成 · ${m[1]}匹`,
    };
    return map[lang];
  }

  // "3 PLANS · ACCORDION" / "1 PLAN · ACCORDION"
  if ((m = /^(\d+)\s+PLANS?\s*·\s*ACCORDION$/i.exec(s))) {
    const n = m[1] ?? '';
    const map: Record<NonEnGuideLang, string> = {
      fr: `${n} PLAN${n === '1' ? '' : 'S'} · DÉPLIABLE`,
      it: `${n} PIAN${n === '1' ? 'O' : 'I'} · ESPANDIBILE`,
      es: `${n} PLAN${n === '1' ? '' : 'ES'} · DESPLEGABLE`,
      ja: `${n}プラン · 展開式`,
    };
    return map[lang];
  }

  // "2 PICKS" / "1 PICK"
  if ((m = /^(\d+)\s+PICKS?$/i.exec(s))) {
    const n = m[1] ?? '';
    const map: Record<NonEnGuideLang, string> = {
      fr: `${n} CHOIX`,
      it: `${n} SCELT${n === '1' ? 'A' : 'E'}`,
      es: `${n} OPCI${n === '1' ? 'ÓN' : 'ONES'}`,
      ja: `おすすめ ${n}体`,
    };
    return map[lang];
  }

  // "· Lv 18 Cap Unlock" / "Lv 18 Cap Unlock"
  if ((m = /^(·\s*)?Lv\.?\s*(\d+)\s+Cap\s+Unlock$/i.exec(s))) {
    const dot = m[1] ? '· ' : '';
    const map: Record<NonEnGuideLang, string> = {
      fr: `${dot}Débloque limite Niv. ${m[2]}`,
      it: `${dot}Sblocca limite Lv ${m[2]}`,
      es: `${dot}Desbloquea límite Nv. ${m[2]}`,
      ja: `${dot}Lv ${m[2]} 上限解放`,
    };
    return map[lang];
  }

  // "3 Choices · Lv 5" / "Gift moves · Lv 5"
  if ((m = /^(\d+)\s+Choices?\s*·\s*Lv\.?\s*(\d+)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `${m[1]} choix · Niv. ${m[2]}`,
      it: `${m[1]} scelte · Lv ${m[2]}`,
      es: `${m[1]} opciones · Nv. ${m[2]}`,
      ja: `${m[1]}体から選択 · Lv ${m[2]}`,
    };
    return map[lang];
  }
  if ((m = /^Gift moves\s*·\s*Lv\.?\s*(\d+)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Capacités du cadeau · Niv. ${m[1]}`,
      it: `Mosse regalo · Lv ${m[1]}`,
      es: `Movimientos del regalo · Nv. ${m[1]}`,
      ja: `受取時の技 · Lv ${m[1]}`,
    };
    return map[lang];
  }

  // "RIVAL BATTLE #1"
  if ((m = /^RIVAL BATTLE\s*#(\d+)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `COMBAT RIVAL #${m[1]}`,
      it: `LOTTA RIVALE #${m[1]}`,
      es: `COMBATE RIVAL #${m[1]}`,
      ja: `ライバル戦 #${m[1]}`,
    };
    return map[lang];
  }

  // "2 Floors" / "1 Item · 2 Floors"
  if ((m = /^(\d+)\s+Floors?$/i.exec(s))) {
    const n = m[1] ?? '';
    const map: Record<NonEnGuideLang, string> = {
      fr: `${n} étage${n === '1' ? '' : 's'}`,
      it: `${n} pian${n === '1' ? 'o' : 'i'}`,
      es: `${n} planta${n === '1' ? '' : 's'}`,
      ja: `${n}フロア`,
    };
    return map[lang];
  }
  if ((m = /^(\d+)\s+Items?\s*·\s*(\d+)\s+Floors?$/i.exec(s))) {
    const items = m[1] ?? '';
    const floors = m[2] ?? '';
    const map: Record<NonEnGuideLang, string> = {
      fr: `${items} objet${items === '1' ? '' : 's'} · ${floors} étage${floors === '1' ? '' : 's'}`,
      it: `${items} strument${items === '1' ? 'o' : 'i'} · ${floors} pian${floors === '1' ? 'o' : 'i'}`,
      es: `${items} objeto${items === '1' ? '' : 's'} · ${floors} planta${floors === '1' ? '' : 's'}`,
      ja: `道具 ${items}個 · ${floors}フロア`,
    };
    return map[lang];
  }

  // Atlas Key band headers with counts: "Buildings & Interiors (7)", "Trainers (3)", "Stairs, Floors & Rooms (1)"
  if (
    (m =
      /^(Buildings & Interiors|Trainers|Stairs, Floors & Rooms|Items|Events|Encounters|Wild Encounters|Gifts & Trades)\s*\((\d+)\)$/i.exec(
        s,
      ))
  ) {
    const hdrMap: Readonly<Record<string, Record<NonEnGuideLang, string>>> = {
      'buildings & interiors': {
        fr: 'Bâtiments & Intérieurs',
        it: 'Edifici e Interni',
        es: 'Edificios e Interiores',
        ja: '建物・施設',
      },
      trainers: { fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
      'stairs, floors & rooms': {
        fr: 'Escaliers, Étages & Salles',
        it: 'Scale, Piani e Stanze',
        es: 'Escaleras, Plantas y Salas',
        ja: '階段・フロア・部屋',
      },
      items: { fr: 'Objets', it: 'Strumenti', es: 'Objetos', ja: 'どうぐ' },
      events: { fr: 'Événements', it: 'Eventi', es: 'Eventos', ja: 'イベント' },
      encounters: { fr: 'Rencontres', it: 'Incontri', es: 'Encuentros', ja: '出現ポケモン' },
      'wild encounters': {
        fr: 'Rencontres sauvages',
        it: 'Incontri selvatici',
        es: 'Encuentros salvajes',
        ja: '野生のポケモン',
      },
      'gifts & trades': {
        fr: 'Cadeaux & Échanges',
        it: 'Regali e Scambi',
        es: 'Regalos e Intercambios',
        ja: 'ギフト・交換',
      },
    };
    const key = (m[1] ?? '').toLowerCase();
    const tr = hdrMap[key]?.[lang];
    if (tr) {
      return `${tr} (${m[2]})`;
    }
  }

  // Pokédex filter counters & card snippets: "Retyped (240)", "Buffed/Edited (1260)", "Showing 40 of 1,372 forms", "· 23 Mvs"
  if ((m = /^Retyped\s*\((\d+)\)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Type modifié (${m[1]})`,
      it: `Tipo cambiato (${m[1]})`,
      es: `Tipo cambiado (${m[1]})`,
      ja: `タイプ変更 (${m[1]})`,
    };
    return map[lang];
  }
  if ((m = /^Buffed\/Edited\s*\((\d+)\)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Améliorés / Modifiés (${m[1]})`,
      it: `Potenziati / Modificati (${m[1]})`,
      es: `Mejorados / Editados (${m[1]})`,
      ja: `強化・調整済 (${m[1]})`,
    };
    return map[lang];
  }
  if ((m = /^Showing\s+([\d,]+)\s+of\s+([\d,]+)\s+forms$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Affichage de ${m[1]} sur ${m[2]} formes`,
      it: `${m[1]} di ${m[2]} forme mostrate`,
      es: `Mostrando ${m[1]} de ${m[2]} formas`,
      ja: `${m[2]}フォルム中 ${m[1]}件を表示`,
    };
    return map[lang];
  }
  if ((m = /^·\s*(\d+)\s+Mvs$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `· ${m[1]} cap.`,
      it: `· ${m[1]} mosse`,
      es: `· ${m[1]} movs`,
      ja: `· 技${m[1]}`,
    };
    return map[lang];
  }

  // Patcher status helpers
  if ((m = /^Expected\s+([\d.]+\s*MB)\s*·\s*Required for all official builds$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Attendu ${m[1]} · Requis pour toutes les versions officielles`,
      it: `Attesi ${m[1]} · Richiesto per tutte le build ufficiali`,
      es: `Esperado ${m[1]} · Obligatorio para todas las compilaciones oficiales`,
      ja: `想定サイズ ${m[1]} · すべての公式ビルドに必須`,
    };
    return map[lang];
  }
  if ((m = /^Waiting for\s+(.+)$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `En attente de ${m[1]}`,
      it: `In attesa di ${m[1]}`,
      es: `Esperando ${m[1]}`,
      ja: `${m[1]} を待機中`,
    };
    return map[lang];
  }
  if ((m = /^Select or drop your\s+(.+?)\s+in Step\s+(\d+)\s+first\.$/i.exec(s))) {
    const map: Record<NonEnGuideLang, string> = {
      fr: `Sélectionnez ou déposez d’abord votre ${m[1]} à l’étape ${m[2]}.`,
      it: `Seleziona o trascina prima ${m[1]} al passaggio ${m[2]}.`,
      es: `Selecciona o suelta primero tu ${m[1]} en el paso ${m[2]}.`,
      ja: `先にステップ${m[2]}で ${m[1]} を選択またはドロップしてください。`,
    };
    return map[lang];
  }

  return null;
}
