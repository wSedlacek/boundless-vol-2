import type { GuideLang } from './i18n';

export type LangRow = Record<Exclude<GuideLang, 'en'>, string>;

/**
 * Comprehensive built-in exact-phrase translation dictionary (FR, IT, ES, JA)
 * for instant 0ms offline localization of all Guide navigation, Walkthrough headings,
 * Reference Appendices, Pokédex, Trainer Profile, Damage Calc, PC Boxes,
 * Shiny Hunt, World Map, and 3DS Patcher chrome.
 * Keys are normalized lowercase English strings (trimmed, collapsed whitespace).
 */
export const PHRASE_DICT: Record<string, LangRow> = {
  // Topbar & Navigation
  'reference': { fr: 'Référence', it: 'Riferimento', es: 'Referencia', ja: 'データ' },
  'ref': { fr: 'Réf', it: 'Rif', es: 'Ref', ja: '資料' },
  'types': { fr: 'Types', it: 'Tipi', es: 'Tipos', ja: 'タイプ' },
  'pokédex': { fr: 'Pokédex', it: 'Pokédex', es: 'Pokédex', ja: '図鑑' },
  'dex': { fr: 'Dex', it: 'Dex', es: 'Dex', ja: '図鑑' },
  'walkthrough': { fr: 'Aventure', it: 'Guida', es: 'Guía', ja: '攻略' },
  'guide': { fr: 'Guide', it: 'Guida', es: 'Guía', ja: '攻略' },
  'starter': { fr: 'Starter', it: 'Starter', es: 'Inicial', ja: '御三家' },
  'easy': { fr: 'Facile', it: 'Facile', es: 'Fácil', ja: 'アシスト' },
  'normal': { fr: 'Normal', it: 'Normale', es: 'Normal', ja: 'ノーマル' },
  'challenge': { fr: 'Défi', it: 'Sfida', es: 'Desafío', ja: 'チャレンジ' },
  'easy mode': { fr: 'Mode Facile', it: 'Modalità Facile', es: 'Modo Fácil', ja: 'アシストモード' },
  'normal mode': { fr: 'Mode Normal', it: 'Modalità Normale', es: 'Modo Normal', ja: 'ノーマルモード' },
  'challenge mode': { fr: 'Mode Défi', it: 'Modalità Sfida', es: 'Modo Desafío', ja: 'チャレンジモード' },
  'auto': { fr: 'Auto', it: 'Auto', es: 'Auto', ja: '自動' },
  'light': { fr: 'Clair', it: 'Chiaro', es: 'Claro', ja: 'ライト' },
  'dark': { fr: 'Sombre', it: 'Scuro', es: 'Oscuro', ja: 'ダーク' },
  'top': { fr: 'Haut', it: 'Su', es: 'Arriba', ja: '先頭' },
  'back to top': { fr: 'Haut de page', it: 'Torna su', es: 'Volver arriba', ja: '先頭へ戻る' },

  // Companion Ribbon
  'world map': { fr: 'Carte', it: 'Mappa', es: 'Mapa', ja: 'マップ' },
  'tutors': { fr: 'Maîtres', it: 'Insegnam.', es: 'Tutores', ja: '教え技' },
  'facilities': { fr: 'Lieux', it: 'Strutture', es: 'Instalac.', ja: '施設' },
  '3ds patcher': { fr: 'Patcheur 3DS', it: 'Patcher 3DS', es: 'Parcheador 3DS', ja: '3DSパッチ' },
  'team': { fr: 'Équipe', it: 'Squadra', es: 'Equipo', ja: '手持ち' },
  'active party': { fr: 'Équipe active', it: 'Squadra attiva', es: 'Equipo activo', ja: '現在の手持ち' },
  'open team hub →': { fr: 'Ouvrir l’Équipe →', it: 'Apri Squadra →', es: 'Abrir Equipo →', ja: '手持ち管理へ →' },
  'team hub →': { fr: 'Hub Équipe →', it: 'Hub Squadra →', es: 'Hub Equipo →', ja: '手持ち管理 →' },
  'no active party synced yet': { fr: 'Aucune équipe synchronisée', it: 'Nessuna squadra sincronizzata', es: 'Sin equipo sincronizado aún', ja: '手持ちはまだ同期されていません' },
  'connect 3ds livesync or import a local .sav file to inspect your party anywhere.': {
    fr: 'Connectez 3DS LiveSync ou importez un fichier .sav local pour voir votre équipe partout.',
    it: 'Collega 3DS LiveSync o importa un file .sav locale per consultare la squadra ovunque.',
    es: 'Conecta 3DS LiveSync o importa un archivo .sav local para ver tu equipo en cualquier momento.',
    ja: '3DS LiveSyncに接続するかローカルの .sav を読み込むと、どこからでも手持ちを確認できます。',
  },
  'import save / sync': { fr: 'Importer / Sync', it: 'Importa / Sync', es: 'Importar / Sync', ja: '読込・同期' },

  // Breadcrumbs & Section Titles
  'map & contents': { fr: 'Carte & Sommaire', it: 'Mappa e Indice', es: 'Mapa e Índice', ja: 'マップ・目次' },
  'map & table of contents': { fr: 'Carte & Table des Matières', it: 'Mappa e Indice', es: 'Mapa y Tabla de Contenidos', ja: 'マップ・目次' },
  'controls, bag & options': { fr: 'Contrôles, Sac & Options', it: 'Comandi, Borsa e Opzioni', es: 'Controles, Mochila y Opciones', ja: '操作・バッグ・設定' },
  "trainer's school": { fr: 'École des Dresseurs', it: 'Scuola Allenatori', es: 'Escuela de Entrenadores', ja: 'トレーナースクール' },
  'trainer’s school': { fr: 'École des Dresseurs', it: 'Scuola Allenatori', es: 'Escuela de Entrenadores', ja: 'トレーナースクール' },
  '18×18 type effectiveness chart': { fr: 'Table des Types 18×18', it: 'Tabella Tipi 18×18', es: 'Tabla de Tipos 18×18', ja: '18×18 タイプ相性表' },
  'reference compendium': { fr: 'Compendium de Référence', it: 'Compendio di Riferimento', es: 'Compendio de Referencia', ja: 'リファレンスデータ集' },
  'complete reference compendium': { fr: 'Compendium de Référence Complet', it: 'Compendio di Riferimento Completo', es: 'Compendio de Referencia Completo', ja: '完全リファレンスデータ集' },
  'trainer profile & livesync': { fr: 'Profil Dresseur & LiveSync', it: 'Profilo Allenatore & LiveSync', es: 'Perfil de Entrenador y LiveSync', ja: 'トレーナープロフィール・同期' },
  '3ds cia & rom patcher': { fr: 'Patcheur 3DS CIA & ROM', it: 'Patcher 3DS CIA e ROM', es: 'Parcheador 3DS CIA y ROM', ja: '3DS CIA・ROM パッチャー' },
  'new 3ds cia & rom patcher': { fr: 'Patcheur New 3DS CIA & ROM', it: 'Patcher New 3DS CIA e ROM', es: 'Parcheador New 3DS CIA y ROM', ja: 'New 3DS CIA・ROM パッチャー' },
  'volume 2 · national pokédex': { fr: 'Volume 2 · Pokédex National', it: 'Volume 2 · Pokédex Nazionale', es: 'Volumen 2 · Pokédex Nacional', ja: '第2巻・全国図鑑' },

  // Profile Hub Tabs & Headers
  'trainer profile, team & companion hub': { fr: 'Profil Dresseur, Équipe & Compagnon', it: 'Profilo Allenatore, Squadra e Companion', es: 'Perfil de Entrenador, Equipo y Asistente', ja: 'トレーナープロフィール・手持ち・コンパニオン' },
  'trainer profile': { fr: 'Profil Dresseur', it: 'Profilo Allenatore', es: 'Perfil', ja: 'プロフィール' },
  'overview & sync': { fr: 'Aperçu & Sync', it: 'Panoramica & Sync', es: 'Resumen y Sync', ja: '概要・同期' },
  'sync': { fr: 'Sync', it: 'Sync', es: 'Sync', ja: '同期' },
  'unova connect': { fr: 'Unova Connect', it: 'Unova Connect', es: 'Unova Connect', ja: 'イッシュ連携' },
  'unova': { fr: 'Unys', it: 'Unima', es: 'Teselia', ja: 'イッシュ' },
  'johto': { fr: 'Johto', it: 'Johto', es: 'Johto', ja: 'ジョウト' },
  'team & coverage': { fr: 'Équipe & Couverture', it: 'Squadra e Copertura', es: 'Equipo y Cobertura', ja: '手持ち・タイプ相性' },
  'pc boxes (40)': { fr: 'Boîtes PC (40)', it: 'Box PC (40)', es: 'Cajas PC (40)', ja: 'PCボックス (40)' },
  'pc boxes': { fr: 'Boîtes PC', it: 'Box PC', es: 'Cajas PC', ja: 'PCボックス' },
  'boxes': { fr: 'Boîtes', it: 'Box', es: 'Cajas', ja: 'ボックス' },
  'damage calc': { fr: 'Calc. Dégâts', it: 'Calc. Danni', es: 'Calc. Daño', ja: 'ダメージ計算' },
  'calc': { fr: 'Calc', it: 'Calc', es: 'Calc', ja: 'ダメ計' },
  'shiny hunt': { fr: 'Chasse Shiny', it: 'Caccia Shiny', es: 'Caza Shiny', ja: '色違い厳選' },
  'shiny': { fr: 'Shiny', it: 'Shiny', es: 'Shiny', ja: '色違い' },
  'companion tools': { fr: 'Outils Compagnon', it: 'Strumenti', es: 'Herramientas', ja: 'ツール' },
  'tools': { fr: 'Outils', it: 'Strumenti', es: 'Herram.', ja: 'ツール' },
  'card png': { fr: 'Carte PNG', it: 'Scheda PNG', es: 'Tarjeta PNG', ja: 'カードPNG' },

  // Overview & Sync
  'manual checklist profile': { fr: 'Profil Liste Manuelle', it: 'Profilo Checklist Manuale', es: 'Perfil de Lista Manual', ja: '手動チェックリストプロフィール' },
  'manual checklist': { fr: 'Liste Manuelle', it: 'Checklist Manuale', es: 'Lista Manual', ja: '手動モード' },
  'manual mode': { fr: 'Mode Manuel', it: 'Modalità Manuale', es: 'Modo Manual', ja: '手動モード' },
  'trainer id': { fr: 'ID Dresseur', it: 'ID Allenatore', es: 'ID Entrenador', ja: 'トレーナーID' },
  'play time': { fr: 'Temps de jeu', it: 'Tempo di gioco', es: 'Tiempo de juego', ja: 'プレイ時間' },
  'money': { fr: 'Argent', it: 'Soldi', es: 'Dinero', ja: 'おこづかい' },
  'difficulty / starter': { fr: 'Difficulté / Starter', it: 'Difficoltà / Starter', es: 'Dificultad / Inicial', ja: '難易度 / 御三家' },
  'current location': { fr: 'Lieu actuel', it: 'Posizione attuale', es: 'Ubicación actual', ja: '現在地' },
  '3ds livesync': { fr: '3DS LiveSync', it: '3DS LiveSync', es: '3DS LiveSync', ja: '3DS LiveSync' },
  'offline': { fr: 'Hors ligne', it: 'Offline', es: 'Sin conexión', ja: 'オフライン' },
  'online': { fr: 'En ligne', it: 'Online', es: 'En línea', ja: 'オンライン' },
  'scan 3ds qr code': { fr: 'Scanner le QR Code 3DS', it: 'Scansiona QR Code 3DS', es: 'Escanear código QR 3DS', ja: '3DS QRコードをスキャン' },
  'instant wireless connect via camera': { fr: 'Connexion sans fil instantanée par caméra', it: 'Connessione wireless istantanea via fotocamera', es: 'Conexión inalámbrica instantánea por cámara', ja: 'カメラで即座にワイヤレス接続' },
  'connect': { fr: 'Connecter', it: 'Connetti', es: 'Conectar', ja: '接続' },
  'disconnect': { fr: 'Déconnecter', it: 'Disconnetti', es: 'Desconectar', ja: '切断' },
  'auto-follow battles & zones': { fr: 'Suivi auto des combats & zones', it: 'Segui auto lotte e zone', es: 'Seguimiento auto de combates y zonas', ja: '戦闘・エリア自動追従' },
  'auto-scrolls guide & checks off progress live': { fr: 'Fait défiler le guide et coche la progression en direct', it: 'Scorre la guida e aggiorna i progressi dal vivo', es: 'Desplaza la guía y marca el progreso en vivo', ja: 'ガイドを自動スクロールし進行をリアルタイム記録' },
  'local save file': { fr: 'Fichier de sauvegarde local', it: 'File di salvataggio locale', es: 'Archivo de guardado local', ja: 'ローカルセーブデータ' },
  'no file': { fr: 'Aucun fichier', it: 'Nessun file', es: 'Sin archivo', ja: '未選択' },
  'drop your save file here': { fr: 'Déposez votre sauvegarde ici', it: 'Trascina qui il file di salvataggio', es: 'Arrastra tu archivo de guardado aquí', ja: 'セーブデータをここにドロップ' },
  'choose file': { fr: 'Choisir un fichier', it: 'Scegli file', es: 'Elegir archivo', ja: 'ファイルを選択' },
  '100% local in browser': { fr: '100% local dans le navigateur', it: '100% locale nel browser', es: '100% local en el navegador', ja: 'ブラウザ内で完全ローカル処理' },
  'auto-sync': { fr: 'Sync Auto', it: 'Sync Auto', es: 'Sincro Auto', ja: '自動同期' },
  'clear imported save': { fr: 'Effacer la sauvegarde', it: 'Cancella salvataggio', es: 'Borrar guardado', ja: '読み込みデータを消去' },
  'next story objective': { fr: 'Prochain objectif de l’histoire', it: 'Prossimo obiettivo storia', es: 'Siguiente objetivo de historia', ja: '次のストーリー目標' },
  'open chapter →': { fr: 'Ouvrir le chapitre →', it: 'Apri capitolo →', es: 'Abrir capítulo →', ja: 'チャプターを開く →' },
  'up next:': { fr: 'À suivre :', it: 'Prossimi:', es: 'A continuación:', ja: '次の予定:' },
  'national dex caught': { fr: 'Pokédex National capturé', it: 'Pokédex Nazionale catturati', es: 'Pokédex Nacional capturados', ja: '全国図鑑 捕獲数' },
  'shiny dex': { fr: 'Pokédex Shiny', it: 'Pokédex Shiny', es: 'Pokédex Shiny', ja: '色違い図鑑' },
  'verified from party & pc': { fr: 'Vérifié depuis Équipe & PC', it: 'Verificato da Squadra e PC', es: 'Verificado desde Equipo y PC', ja: '手持ち・PCから検証済み' },
  'all': { fr: 'Tous', it: 'Tutti', es: 'Todos', ja: 'すべて' },
  'caught': { fr: 'Capturés', it: 'Catturati', es: 'Capturados', ja: '捕獲済' },
  'missing': { fr: 'Manquants', it: 'Mancanti', es: 'Faltantes', ja: '未捕獲' },
  'import save for bag verification': { fr: 'Importer une sauvegarde pour vérifier le Sac', it: 'Importa un salvataggio per verificare la Borsa', es: 'Importa un guardado para verificar la Mochila', ja: 'バッグ検証のためセーブを読み込み' },
  'bag + species verified': { fr: 'Sac + Espèces vérifiés', it: 'Borsa + Specie verificati', es: 'Mochila + Especies verificadas', ja: 'バッグ・図鑑 検証済み' },

  // Damage Calculator & PC Boxes & Shiny Hunt & Tools
  'attacker': { fr: 'Attaquant', it: 'Attaccante', es: 'Atacante', ja: '攻撃側' },
  'defender': { fr: 'Défenseur', it: 'Difensore', es: 'Defensor', ja: '防御側' },
  'battlefield': { fr: 'Terrain', it: 'Campo', es: 'Campo', ja: '場の状態' },
  'swap': { fr: 'Inverser', it: 'Scambia', es: 'Intercambiar', ja: '入替' },
  'reset': { fr: 'Réinit.', it: 'Reset', es: 'Reiniciar', ja: 'リセット' },
  'species': { fr: 'Espèce', it: 'Specie', es: 'Especie', ja: 'ポケモン' },
  'move': { fr: 'Capacité', it: 'Mossa', es: 'Movimiento', ja: '技' },
  'moves': { fr: 'Capacités', it: 'Mosse', es: 'Movimientos', ja: '技' },
  'ability': { fr: 'Talent', it: 'Abilità', es: 'Habilidad', ja: '特性' },
  'held item': { fr: 'Objet tenu', it: 'Strumento', es: 'Objeto', ja: '持ち物' },
  'item': { fr: 'Objet', it: 'Strumento', es: 'Objeto', ja: 'どうぐ' },
  'nature': { fr: 'Nature', it: 'Natura', es: 'Naturaleza', ja: 'せいかく' },
  'level': { fr: 'Niveau', it: 'Livello', es: 'Nivel', ja: 'レベル' },
  'weather': { fr: 'Météo', it: 'Meteo', es: 'Clima', ja: '天候' },
  'none': { fr: 'Aucun', it: 'Nessuno', es: 'Ninguno', ja: 'なし' },
  'sun': { fr: 'Soleil', it: 'Sole', es: 'Sol', ja: 'にほんばれ' },
  'rain': { fr: 'Pluie', it: 'Pioggia', es: 'Lluvia', ja: 'あめ' },
  'sand': { fr: 'Sable', it: 'Sabbia', es: 'Arena', ja: 'すなあらし' },
  'hail': { fr: 'Grêle', it: 'Grandine', es: 'Granizo', ja: 'あられ' },
  'reflect': { fr: 'Protection', it: 'Riflesso', es: 'Reflejo', ja: 'リフレクター' },
  'light screen': { fr: 'Mur Lumière', it: 'Schermoluce', es: 'Pantalla Luz', ja: 'ひかりのかべ' },
  'tailwind': { fr: 'Vent Arrière', it: 'Ventoincoda', es: 'Viento Afín', ja: 'おいかぜ' },
  'trick room': { fr: 'Distorsion', it: 'Distortozona', es: 'Espacio Raro', ja: 'トリックルーム' },
  'stealth rock': { fr: 'Piège de Roc', it: 'Levitoroccia', es: 'Trampa Rocas', ja: 'ステルスロック' },
  'crit': { fr: 'Critique', it: 'Brutto Colpo', es: 'Crítico', ja: '急所' },
  'burn': { fr: 'Brûlure', it: 'Scottatura', es: 'Quemadura', ja: 'やけど' },
  'spread': { fr: 'Zone', it: 'Multiplo', es: 'Área', ja: '複数対象' },
  'doubles': { fr: 'Duo', it: 'Doppio', es: 'Dobles', ja: 'ダブル' },
  'singles': { fr: 'Solo', it: 'Singolo', es: 'Individuales', ja: 'シングル' },
  'helping hand': { fr: 'Coup d’Main', it: 'Altruismo', es: 'Refuerzo', ja: 'てだすけ' },
  'gravity': { fr: 'Gravité', it: 'Gravità', es: 'Gravedad', ja: 'じゅうりょく' },
  'switch-in ai': { fr: 'IA de Switch', it: 'IA Switch', es: 'IA de Cambio', ja: '死に出しAI' },
  '16 rolls': { fr: '16 jets', it: '16 tiri', es: '16 tiradas', ja: '16乱数' },
  'select a stored pokémon': { fr: 'Sélectionner un Pokémon stocké', it: 'Seleziona un Pokémon nei Box', es: 'Selecciona un Pokémon guardado', ja: 'ボックスのポケモンを選択' },
  '→ attacker': { fr: '→ Attaquant', it: '→ Attaccante', es: '→ Atacante', ja: '→ 攻撃側' },
  '→ defender': { fr: '→ Défenseur', it: '→ Difensore', es: '→ Defensor', ja: '→ 防御側' },
  '+ planner': { fr: '+ Équipe', it: '+ Squadra', es: '+ Equipo', ja: '+ 編成へ' },
  'full sheet →': { fr: 'Fiche complète →', it: 'Scheda completa →', es: 'Ficha completa →', ja: '詳細 →' },
  'synced party': { fr: 'Équipe synchronisée', it: 'Squadra sincronizzata', es: 'Equipo sincronizado', ja: '同期済み手持ち' },
  'team planner': { fr: 'Planificateur d’équipe', it: 'Pianifica Squadra', es: 'Planificador de Equipo', ja: 'パーティ編成' },
  'dex zones & journal': { fr: 'Zones Dex & Journal', it: 'Zone Dex e Diario', es: 'Zonas Dex y Diario', ja: '図鑑エリア・日誌' },
  'pokémon comparator': { fr: 'Comparateur Pokémon', it: 'Comparatore Pokémon', es: 'Comparador Pokémon', ja: 'ポケモン比較' },
  'save vault & memory link': { fr: 'Coffre & Chronoliens', it: 'Archivio e Asse dei Ricordi', es: 'Bóveda y Nexo Recuerdo', ja: 'セーブ保管庫・思い出リンク' },

  // Table Headers & Reference Appendices
  'type': { fr: 'Type', it: 'Tipo', es: 'Tipo', ja: 'タイプ' },
  'cat': { fr: 'Cat.', it: 'Cat.', es: 'Cat.', ja: '分類' },
  'bp': { fr: 'Puis.', it: 'Pot.', es: 'Pot.', ja: '威力' },
  'acc': { fr: 'Préc.', it: 'Prec.', es: 'Prec.', ja: '命中' },
  'price': { fr: 'Prix', it: 'Prezzo', es: 'Precio', ja: '価格' },
  'availability / source': { fr: 'Disponibilité / Source', it: 'Disponibilità / Fonte', es: 'Disponibilidad / Fuente', ja: '入手方法・場所' },
  'tutor & cost': { fr: 'Maître & Coût', it: 'Insegnamosse e Costo', es: 'Tutor y Coste', ja: '教え技・必要数' },
  'learners': { fr: 'Compatibles', it: 'Compatibili', es: 'Compatibles', ja: '習得可能' },
  'shard farming guide': { fr: 'Guide de farm des Tessons', it: 'Guida al farming di Cocci', es: 'Guía de farmeo de Partes', ja: 'かけら集めガイド' },
  'wild pokémon': { fr: 'Pokémon sauvages', it: 'Pokémon selvatici', es: 'Pokémon salvajes', ja: '野生ポケモン' },
  'trainers': { fr: 'Dresseurs', it: 'Allenatori', es: 'Entrenadores', ja: 'トレーナー' },
  'items & tms': { fr: 'Objets & CT', it: 'Strumenti e MT', es: 'Objetos y MT', ja: 'どうぐ・技マシン' },
  'done': { fr: 'Fait', it: 'Fatto', es: 'Hecho', ja: '達成' },
  'jump to walkthrough →': { fr: 'Aller au guide →', it: 'Vai alla guida →', es: 'Ir a la guía →', ja: '攻略へ移動 →' },
  '100% complete': { fr: '100% terminé', it: '100% completo', es: '100% completo', ja: '100% 完了' },
  'started': { fr: 'Commencé', it: 'Iniziato', es: 'Iniciado', ja: '進行中' },
  'unexplored': { fr: 'Inexploré', it: 'Inesplorato', es: 'Sin explorar', ja: '未探索' },
  'click any city, route, or dungeon to inspect': {
    fr: 'Cliquez sur une ville, route ou donjon pour inspecter',
    it: 'Clicca su una città, percorso o dungeon per ispezionare',
    es: 'Haz clic en cualquier ciudad, ruta o mazmorra para inspeccionar',
    ja: '街・道路・ダンジョンをクリックして詳細を表示',
  },
  'open map pins →': { fr: 'Voir sur la carte →', it: 'Apri punti mappa →', es: 'Ver pines en mapa →', ja: 'マップピンを見る →' },
  'overworld items & pickups': { fr: 'Objets au sol', it: 'Strumenti sulla mappa', es: 'Objetos en mapa', ja: 'フィールドのどうぐ' },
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

  // 3DS Patcher
  '1. choose output build': { fr: '1. Choisir la version de sortie', it: '1. Scegli la build di output', es: '1. Elegir compilación de salida', ja: '1. 出力ビルドを選択' },
  '2. select clean .nds rom': { fr: '2. Sélectionner la ROM .nds propre', it: '2. Seleziona ROM .nds pulita', es: '2. Seleccionar ROM .nds limpia', ja: '2. クリーンな .nds ROM を選択' },
  '3. build & save': { fr: '3. Générer & Enregistrer', it: '3. Crea e Salva', es: '3. Generar y Guardar', ja: '3. ビルドして保存' },
  'build & save .cia': { fr: 'Générer & Enregistrer .cia', it: 'Crea e Salva .cia', es: 'Generar y Guardar .cia', ja: '.cia をビルドして保存' },
  'choose .nds': { fr: 'Choisir .nds', it: 'Scegli .nds', es: 'Elegir .nds', ja: '.nds を選択' },
  'browse': { fr: 'Parcourir', it: 'Sfoglia', es: 'Examinar', ja: '参照' },
  'output target': { fr: 'Cible de sortie', it: 'Target output', es: 'Destino', ja: '出力ターゲット' },
  'base .nds rom': { fr: 'ROM .nds de base', it: 'ROM .nds base', es: 'ROM .nds base', ja: 'ベース .nds ROM' },
  'build .cia': { fr: 'Générer .cia', it: 'Crea .cia', es: 'Generar .cia', ja: '.cia ビルド' },
  'local mode': { fr: 'Mode local', it: 'Modalità locale', es: 'Modo local', ja: 'ローカルモード' },
  'custom local patch file': { fr: 'Fichier patch local personnalisé', it: 'File patch locale personalizzato', es: 'Archivo de parche local personalizado', ja: 'カスタムローカルパッチファイル' },
  'open trainer profile & livesync →': { fr: 'Ouvrir Profil Dresseur & LiveSync →', it: 'Apri Profilo Allenatore e LiveSync →', es: 'Abrir Perfil y LiveSync →', ja: 'トレーナープロフィール・同期を開く →' },

  // Common Actions & Placeholders
  'item & treasure directory': { fr: 'Répertoire des Objets & Trésors', it: 'Archivio Strumenti e Tesori', es: 'Directorio de Objetos y Tesoros', ja: 'どうぐ・お宝ディレクトリ' },
  'shops': { fr: 'Boutiques', it: 'Negozi', es: 'Tiendas', ja: 'ショップ' },
  'pickups': { fr: 'Objets au sol', it: 'Raccolti', es: 'Objetos en mapa', ja: '拾得場所' },
  'gifts & events': { fr: 'Cadeaux & Événements', it: 'Regali ed Eventi', es: 'Regalos y Eventos', ja: 'ギフト・イベント' },
  'mart': { fr: 'Boutique', it: 'Market', es: 'Tienda', ja: 'ショップ' },
  'world': { fr: 'Monde', it: 'Mondo', es: 'Mundo', ja: 'フィールド' },
  'hidden': { fr: 'Caché', it: 'Nascosto', es: 'Oculto', ja: '隠し' },
  'grotto': { fr: 'Trouée', it: 'Radura', es: 'Claro', ja: '隠し穴' },
  'pickup': { fr: 'Objet', it: 'Raccolto', es: 'Objeto', ja: '拾得' },
  'gift': { fr: 'Cadeau', it: 'Regalo', es: 'Regalo', ja: 'ギフト' },
  'event': { fr: 'Évén.', it: 'Evento', es: 'Evento', ja: 'イベント' },
  'mega': { fr: 'Méga', it: 'Mega', es: 'Mega', ja: 'メガ' },
  'where to find / buy': { fr: 'Où trouver / acheter', it: 'Dove trovare / acquistare', es: 'Dónde encontrar / comprar', ja: '入手・購入場所' },
  '📍 where to find / buy': { fr: '📍 Où trouver / acheter', it: '📍 Dove trovare / acquistare', es: '📍 Dónde encontrar / comprar', ja: '📍 入手・購入場所' },
  'filter locations…': { fr: 'Filtrer les lieux…', it: 'Filtra luoghi…', es: 'Filtrar ubicaciones…', ja: '場所を絞り込み…' },
  'no matching locations.': { fr: 'Aucun lieu correspondant.', it: 'Nessun luogo corrispondente.', es: 'Sin ubicaciones coincidentes.', ja: '該当する場所がありません。' },
  'obtained via story events, gifts, or npcs — check chapter checklists & maps.': {
    fr: 'Obtenu via des événements, cadeaux ou PNJ — consultez les listes de chapitres et les cartes.',
    it: 'Ottenibile tramite eventi storia, regali o PNG — controlla checklist e mappe dei capitoli.',
    es: 'Obtenido mediante eventos de historia, regalos o PNJ — revisa las listas de capítulos y mapas.',
    ja: 'ストーリーイベント・ギフト・NPCから入手 — 各章のチェックリストとマップを確認してください。',
  },
  'goldenrod dept. 3f': { fr: 'Centre Commercial Doublonville 2e', it: 'Centro Comm. Fiordoropoli 2°P', es: 'C. C. Trigal P3', ja: 'コガネ百貨店 3F' },
  'goldenrod dept. 4f': { fr: 'Centre Commercial Doublonville 3e', it: 'Centro Comm. Fiordoropoli 3°P', es: 'C. C. Trigal P4', ja: 'コガネ百貨店 4F' },
  'goldenrod dept. 5f': { fr: 'Centre Commercial Doublonville 4e', it: 'Centro Comm. Fiordoropoli 4°P', es: 'C. C. Trigal P5', ja: 'コガネ百貨店 5F' },
  'mall nine': { fr: 'Centre Commercial R9', it: 'Centro Comm. R9', es: 'Centro Comercial R9', ja: 'ショッピングモール R9' },
  'pwt grounds — doctor': { fr: 'Site du PWT — Docteur', it: 'Area PWT — Dottore', es: 'Recinto PWT — Doctor', ja: 'PWT会場 — ドクター' },
  'pwt grounds — reminder girl': { fr: 'Site du PWT — Maîtresse des Capacités', it: 'Area PWT — Ricordamosse', es: 'Recinto PWT — Recuerda-movimientos', ja: 'PWT会場 — 技思い出し' },
  'locations': { fr: 'Lieux', it: 'Luoghi', es: 'Ubicaciones', ja: '入手場所' },
  'hidden ability': { fr: 'Talent Caché', it: 'Abilità Nascosta', es: 'Habilidad Oculta', ja: '隠れ特性' },
  'base stats': { fr: 'Stats de Base', it: 'Statistiche Base', es: 'Estadísticas Base', ja: '種族値' },
  'learnset': { fr: 'Capacités apprises', it: 'Mosse apprese', es: 'Movimientos', ja: '覚える技' },
  'evolutions': { fr: 'Évolutions', it: 'Evoluzioni', es: 'Evoluciones', ja: '進化' },
  'pokedex entry': { fr: 'Fiche Pokédex', it: 'Voce Pokédex', es: 'Entrada Pokédex', ja: '図鑑データ' },
  'herbs, incenses & tactical items': { fr: 'Herbes, Encens & Objets Tactiques', it: 'Erbe, Incensi e Strumenti Tattici', es: 'Hierbas, Inciensos y Objetos Tácticos', ja: '漢方・おこう・対戦どうぐ' },
  'back': { fr: 'Retour', it: 'Indietro', es: 'Atrás', ja: '戻る' },
  'close': { fr: 'Fermer', it: 'Chiudi', es: 'Cerrar', ja: '閉じる' },
  'save': { fr: 'Enregistrer', it: 'Salva', es: 'Guardar', ja: '保存' },
  'cancel': { fr: 'Annuler', it: 'Annulla', es: 'Cancelar', ja: 'キャンセル' },
  'copy': { fr: 'Copier', it: 'Copia', es: 'Copiar', ja: 'コピー' },
  'export': { fr: 'Exporter', it: 'Esporta', es: 'Exportar', ja: '書き出し' },
  'import': { fr: 'Importer', it: 'Importa', es: 'Importar', ja: '読み込み' },
  'search': { fr: 'Rechercher', it: 'Cerca', es: 'Buscar', ja: '検索' },
  'filter zone or tm…': { fr: 'Filtrer une zone ou CT…', it: 'Filtra zona o MT…', es: 'Filtrar zona o MT…', ja: 'エリア・技マシンを検索…' },
  'search tutor move, city, or pokémon…': { fr: 'Chercher une capacité, ville ou Pokémon…', it: 'Cerca mossa, città o Pokémon…', es: 'Buscar movimiento, ciudad o Pokémon…', ja: '技・街・ポケモンを検索…' },
  'filter trainer, pokémon, or held item…': { fr: 'Filtrer dresseur, Pokémon ou objet…', it: 'Filtra allenatore, Pokémon o strumento…', es: 'Filtrar entrenador, Pokémon u objeto…', ja: 'トレーナー・ポケモン・持ち物で絞り込み…' },
  'filter item or pokémon...': { fr: 'Filtrer objet ou Pokémon…', it: 'Filtra strumento o Pokémon…', es: 'Filtrar objeto o Pokémon…', ja: 'どうぐ・ポケモンで絞り込み…' },
};

/**
 * Pattern-based instant offline translator for structured recurring game labels
 * (Chapters, Appendices, Counts, Generations, Level Caps, Badges, etc.).
 */
export function translatePattern(raw: string, lang: Exclude<GuideLang, 'en'>): string | null {
  const s = raw.trim();
  if (!s) return null;

  let m: RegExpMatchArray | null;

  // "Chapter N" or "Chapter N · ..."
  if ((m = s.match(/^Chapter\s+(\d+)$/i))) {
    const n = m[1];
    return lang === 'fr' ? `Chapitre ${n}` : lang === 'it' ? `Capitolo ${n}` : lang === 'es' ? `Capítulo ${n}` : `第${n}章`;
  }
  // "Appendix X"
  if ((m = s.match(/^Appendix\s+([A-Z])$/i))) {
    const x = m[1].toUpperCase();
    return lang === 'fr' ? `Annexe ${x}` : lang === 'it' ? `Appendice ${x}` : lang === 'es' ? `Apéndice ${x}` : `付録 ${x}`;
  }
  // "N Trainers"
  if ((m = s.match(/^(\d+)\s+Trainers$/i))) {
    const n = m[1];
    return lang === 'fr' ? `${n} Dresseurs` : lang === 'it' ? `${n} Allenatori` : lang === 'es' ? `${n} Entrenadores` : `トレーナー ${n}人`;
  }
  // "N / 16 Earned"
  if ((m = s.match(/^(\d+)\s*\/\s*(\d+)\s+Earned$/i))) {
    const [, a, b] = m;
    return lang === 'fr' ? `${a} / ${b} obtenus` : lang === 'it' ? `${a} / ${b} ottenute` : lang === 'es' ? `${a} / ${b} obtenidas` : `${a} / ${b} 獲得`;
  }
  // "N/21 Arcs"
  if ((m = s.match(/^(\d+)\s*\/\s*(\d+)\s+Arcs$/i))) {
    const [, a, b] = m;
    return lang === 'fr' ? `${a}/${b} Arcs` : lang === 'it' ? `${a}/${b} Archi` : lang === 'es' ? `${a}/${b} Arcos` : `${a}/${b} 章進行`;
  }
  // "All (69)"
  if ((m = s.match(/^All\s*\((\d+)\)$/i))) {
    const n = m[1];
    return lang === 'fr' ? `Tous (${n})` : lang === 'it' ? `Tutti (${n})` : lang === 'es' ? `Todos (${n})` : `すべて (${n})`;
  }
  // "Special (9)"
  if ((m = s.match(/^Special\s*\((\d+)\)$/i))) {
    const n = m[1];
    return lang === 'fr' ? `Spécial (${n})` : lang === 'it' ? `Speciali (${n})` : lang === 'es' ? `Especial (${n})` : `特別 (${n})`;
  }
  // "Unova (44)" / "Johto (28)"
  if ((m = s.match(/^(Unova|Johto)\s*\((\d+)\)$/i))) {
    const reg = m[1].toLowerCase() === 'unova'
      ? (lang === 'fr' ? 'Unys' : lang === 'it' ? 'Unima' : lang === 'es' ? 'Teselia' : 'イッシュ')
      : (lang === 'ja' ? 'ジョウト' : 'Johto');
    return `${reg} (${m[2]})`;
  }
  // "Unova League (X/8)" / "Johto League (X/8)"
  if ((m = s.match(/^(Unova|Johto)\s+League\s*\((\d+\/\d+)\)$/i))) {
    const isU = m[1].toLowerCase() === 'unova';
    const reg = isU
      ? (lang === 'fr' ? 'Ligue d’Unys' : lang === 'it' ? 'Lega di Unima' : lang === 'es' ? 'Liga de Teselia' : 'イッシュリーグ')
      : (lang === 'fr' ? 'Ligue de Johto' : lang === 'it' ? 'Lega di Johto' : lang === 'es' ? 'Liga de Johto' : 'ジョウトリーグ');
    return `${reg} (${m[2]})`;
  }
  // "Unova Badge N" / "Johto Badge N"
  if ((m = s.match(/^(Unova|Johto)\s+Badge\s+(\d+)$/i))) {
    const isU = m[1].toLowerCase() === 'unova';
    const n = m[2];
    if (lang === 'fr') return `Badge ${isU ? 'Unys' : 'Johto'} ${n}`;
    if (lang === 'it') return `Medaglia ${isU ? 'Unima' : 'Johto'} ${n}`;
    if (lang === 'es') return `Medalla ${isU ? 'Teselia' : 'Johto'} ${n}`;
    return `${isU ? 'イッシュ' : 'ジョウト'}バッジ ${n}`;
  }
  // "N Locations" / "1 Location"
  if ((m = s.match(/^(\d+)\s+Locations?$/i))) {
    const n = m[1];
    return lang === 'fr' ? `${n} Lieu${n === '1' ? '' : 'x'}` : lang === 'it' ? `${n} Luog${n === '1' ? 'o' : 'hi'}` : lang === 'es' ? `${n} Ubicaci${n === '1' ? 'ón' : 'ones'}` : `${n}か所`;
  }
  // "N Pokémon"
  if ((m = s.match(/^(\d+)\s+Pokémon$/i))) {
    const n = m[1];
    return lang === 'ja' ? `ポケモン ${n}匹` : `${n} Pokémon`;
  }
  // "N Moves"
  if ((m = s.match(/^(\d+)\s+Moves$/i))) {
    const n = m[1];
    return lang === 'fr' ? `${n} Capacités` : lang === 'it' ? `${n} Mosse` : lang === 'es' ? `${n} Movimientos` : `技 ${n}種`;
  }
  // "Level Cap: Lv XX" / "Cap Lv XX"
  if ((m = s.match(/^Level Cap:\s*Lv\.?\s*(\d+)$/i))) {
    const lv = m[1];
    return lang === 'fr' ? `Limite Niv. ${lv}` : lang === 'it' ? `Limite Lv ${lv}` : lang === 'es' ? `Límite Nv. ${lv}` : `レベル上限 Lv.${lv}`;
  }
  return null;
}
