export type Language = 'zh' | 'en' | 'ja' | 'ko' | 'de'
export type ArtifactId = 'porcelain' | 'bell' | 'lacquer'

export const languageOptions: { id: Language; label: string; short: string; speech: string }[] = [
  { id: 'zh', label: '中文', short: '中', speech: 'zh-CN' },
  { id: 'en', label: 'English', short: 'EN', speech: 'en-US' },
  { id: 'ja', label: '日本語', short: '日', speech: 'ja-JP' },
  { id: 'ko', label: '한국어', short: '한', speech: 'ko-KR' },
  { id: 'de', label: 'Deutsch', short: 'DE', speech: 'de-DE' },
]

export const museumImage = '/assets/museum.jpg'
export const artisanImage = '/assets/artisan.jpg'
export const restorationImage = '/assets/restoration.jpg'

export interface LocalText {
  zh: string
  en: string
  ja: string
  ko: string
  de: string
}

export interface Artifact {
  id: ArtifactId
  index: string
  era: string
  material: string
  size: string
  collection: string
  accent: string
  name: LocalText
  subtitle: LocalText
  description: LocalText
  meaning: LocalText
}

export const artifacts: Artifact[] = [
  {
    id: 'porcelain', index: '01', era: '数字研究样本 · 青瓷工艺', material: '瓷土、矿物釉料', size: '高 32.6 cm · 口径 12.8 cm', collection: '荆楚工艺数字档案', accent: '#75dec6',
    name: { zh: '青瓷 · 莲瓣纹尊', en: 'Celadon · Lotus Zun', ja: '青磁・蓮弁紋尊', ko: '청자 · 연꽃 무늬 준', de: 'Seladon · Lotus-Zun' },
    subtitle: { zh: '一抹青绿，藏着荆楚山水的温润', en: 'Jingchu landscapes, held in a glaze', ja: '青緑の釉薬に荊楚の山水を宿す', ko: '청록색 유약에 담긴 형초의 산수', de: 'Jingchu-Landschaften in jadegrüner Glasur' },
    description: {
      zh: '青瓷以瓷土为胎，经拉坯、修坯、施釉与高温烧成。莲瓣纹取意清雅与更生，釉面流动的青绿色泽，映出荆楚山水的温润。此模型为工艺演示用数字复原，并非具体馆藏文物。',
      en: 'Celadon begins with porcelain clay, shaped, refined, glazed and fired at high temperature. Lotus petals signify renewal, while the flowing green glaze echoes the landscapes of Jingchu. This is a digital craft study, not a specific museum object.',
      ja: '青磁は瓷土を成形し、施釉して高温で焼成します。蓮弁紋は清雅と再生を象徴し、青緑の釉薬は荊楚の山水を映します。本モデルは工芸研究用のデジタル復元です。',
      ko: '청자는 자기 흙을 성형하고 유약을 입혀 고온에서 소성합니다. 연꽃 무늬는 재생을 상징하며, 청록색 유약은 형초의 산수를 닮았습니다. 본 모델은 공예 연구용 디지털 복원입니다.',
      de: 'Seladon wird aus Porzellanerde geformt, glasiert und bei hoher Hitze gebrannt. Lotosblätter stehen für Erneuerung; die grüne Glasur spiegelt die Landschaft von Jingchu. Dies ist eine digitale Werkstudie, kein bestimmtes Museumsobjekt.',
    },
    meaning: { zh: '莲瓣象征清正与新生，青釉体现天人合一的东方审美。', en: 'Lotus petals evoke integrity and renewal; green glaze reflects harmony with nature.', ja: '蓮弁は清廉と新生を、青釉は自然との調和を象徴します。', ko: '연꽃은 청렴과 새로운 시작을, 청색 유약은 자연과의 조화를 뜻합니다.', de: 'Lotos steht für Integrität und Neubeginn, die Glasur für Naturharmonie.' },
  },
  {
    id: 'bell', index: '02', era: '战国礼乐文化 · 数字演绎', material: '青铜', size: '高 41.2 cm · 铣间 24.5 cm', collection: '荆楚礼乐数字档案', accent: '#d8b66b',
    name: { zh: '青铜 · 楚韵编钟', en: 'Bronze · Chu Bianzhong', ja: '青銅・楚韻編鐘', ko: '청동 · 초나라 편종', de: 'Bronze · Chu-Bianzhong' },
    subtitle: { zh: '一钟双音，听见千年前的礼乐秩序', en: 'Two tones from one bell, echoes of ritual', ja: '一鐘双音、千年の礼楽に耳を澄ます', ko: '하나의 종, 두 개의 음에서 천년의 예악을 듣다', de: 'Zwei Töne, eine Glocke – Rituale aus Bronze' },
    description: {
      zh: '编钟是荆楚礼乐文明的重要象征。合瓦形钟体与复杂调音工艺，使同一口钟可发出两个不同乐音。阵列悬挂的编钟，不只是乐器，也承载着古代社会的礼仪与秩序。本模型为形制数字演绎。',
      en: 'Bianzhong bells embody the ritual music of Jingchu. Their almond-shaped bodies and precise tuning allow two distinct notes from one bell. Arranged in tiers, they express both musical knowledge and social ritual. This model is a digital interpretation.',
      ja: '編鐘は荊楚の礼楽文明の象徴です。合瓦形の鐘体と精密な調音により、一つの鐘で二つの音を奏でます。本モデルは形制のデジタル演繹です。',
      ko: '편종은 형초 예악 문명의 상징입니다. 특수한 종 몸체와 정밀한 조율로 하나의 종에서 두 음을 낼 수 있습니다. 본 모델은 형태를 디지털로 재해석한 것입니다.',
      de: 'Bianzhong-Glocken stehen für die Ritualmusik von Jingchu. Ihre Form und präzise Stimmung ermöglichen zwei Töne pro Glocke. Das Modell ist eine digitale Interpretation.',
    },
    meaning: { zh: '礼以辨异，乐以统同；编钟将声音、技术与礼制融为一体。', en: 'The bells unite sound, technology and ritual in a shared social harmony.', ja: '音・技術・礼制を一つに結び、調和を表します。', ko: '소리와 기술, 예제를 하나로 결합해 조화를 이룹니다.', de: 'Klang, Technik und Ritual verbinden sich zur sozialen Harmonie.' },
  },
  {
    id: 'lacquer', index: '03', era: '楚式漆艺 · 数字研究样本', material: '木胎、天然大漆、矿物色料', size: '长 18.4 cm · 宽 15.6 cm', collection: '楚式漆艺数字档案', accent: '#d97155',
    name: { zh: '楚漆 · 云纹耳杯', en: 'Chu Lacquer · Cloud Ear Cup', ja: '楚漆・雲紋耳杯', ko: '초나라 옻칠 · 구름 무늬 배', de: 'Chu-Lack · Wolken-Ohrenbecher' },
    subtitle: { zh: '层髹成韵，朱黑之间自有浪漫楚风', en: 'Vermilion and black, layers of Chu romance', ja: '朱と黒の重なりに、楚のロマンを見る', ko: '주홍과 흑색 사이에 피어난 초나라의 낭만', de: 'Zinnober und Schwarz, Poesie aus Chu' },
    description: {
      zh: '楚式漆器以木为胎，经多次髹涂、阴干与打磨，再以朱黑彩绘云气纹样。轻薄的器体、流动的线条和强烈的色彩对比，展现楚文化浪漫而自由的精神。本模型为工艺数字演绎。',
      en: 'Chu lacquerware uses a wooden body, repeated layers of natural lacquer, drying and polishing. Cloud motifs in vermilion and black create a sense of movement, expressing the imaginative spirit of Chu. This is a digital craft interpretation.',
      ja: '楚式漆器は木胎に天然漆を幾重にも塗り、陰干しと研磨を経て、朱黒で雲気文を描きます。流動的な線に楚文化の自由な精神が表れています。',
      ko: '초식 칠기는 나무 태에 천연 옻칠을 여러 번 입히고 건조·연마한 뒤 주홍과 흑색으로 구름 무늬를 그립니다. 유동적인 선에 초 문화의 자유로운 정신이 담겨 있습니다.',
      de: 'Chu-Lackarbeiten entstehen aus Holz, vielen Schichten Naturlack und mineralischer Bemalung. Wolkenmuster in Zinnober und Schwarz drücken den freien Geist von Chu aus.',
    },
    meaning: { zh: '云气纹寄托乘风御云的想象，朱黑对比形成独特的楚式美学。', en: 'Cloud patterns express freedom; vermilion and black define Chu aesthetics.', ja: '雲気文は自由な想像を、朱黒の対比は楚の美意識を表します。', ko: '구름 무늬는 자유로운 상상을, 주홍과 흑색의 대비는 초식 미학을 보여줍니다.', de: 'Wolken stehen für Freiheit; Rot und Schwarz prägen die Chu-Ästhetik.' },
  },
]

export interface Copy {
  navExplore: string; navArchive: string; navResearch: string
  heroEyebrow: string; heroTitle: string; heroTagline: string; online: string
  guide: string; guideIntro: string; guideStatus: string; guideHint: string; inputHint: string; ask: string
  quick1: string; quick2: string; quick3: string
  choose: string; chooseHint: string
  featureAI: string; featureAISub: string; featureRestore: string; featureRestoreSub: string
  featureVR: string; featureVRSub: string; featureMaster: string; featureMasterSub: string
  currentView: string; digitalTwin: string; dragHint: string; reset: string; fullscreen: string
  cultureMeaning: string; listen: string; stop: string; postcard: string; masters: string
  youth: string; scholar: string; global: string; viewResearch: string
  artifactInfo: string; craft: string; collection: string; close: string
}

export const translations: Record<Language, Copy> = {
  zh: {
    navExplore: '云游', navArchive: '非遗图鉴', navResearch: '学术资料', heroEyebrow: 'JINGCHU HERITAGE · AI CULTURAL JOURNEY', heroTitle: '荆楚非遗', heroTagline: '让每一次看见，都成为读懂荆楚的开始', online: '数字文脉已连接',
    guide: '你想了解哪件非遗？', guideIntro: '我是「楚楚」，你的非遗向导。不只带你看，更带你读懂器物背后的文化。', guideStatus: 'AI 文化向导', guideHint: '试着问工艺、文化寓意或研究资料', inputHint: '输入你好奇的荆楚非遗…', ask: '发送问题',
    quick1: '如何欣赏青瓷？', quick2: '编钟为何一钟双音？', quick3: '我想做学术研究',
    choose: '选择体验方式', chooseHint: '四种方式，走进荆楚',
    featureAI: 'AI 智能解说', featureAISub: '听懂器物的故事', featureRestore: 'AI 修复影像', featureRestoreSub: '让记忆重焕光彩', featureVR: '虚拟 3D 博物馆', featureVRSub: '触手可及的文化现场', featureMaster: '传承人展播', featureMasterSub: '看见坚守与匠心',
    currentView: '当前体验 · 虚拟 3D 博物馆', digitalTwin: '数字复原', dragHint: '拖动旋转 · 滚轮缩放', reset: '重置视角', fullscreen: '全屏观展',
    cultureMeaning: '文化解读', listen: '聆听讲解', stop: '停止讲解', postcard: 'AI 明信片', masters: '传承人展播',
    youth: '青年趣味探索', scholar: '学者深度研究', global: '全球无界学习', viewResearch: '查看研究资料', artifactInfo: '数字文物资料卡', craft: '工艺与材质', collection: '数字档案', close: '关闭',
  },
  en: {
    navExplore: 'Explore', navArchive: 'Archive', navResearch: 'Research', heroEyebrow: 'JINGCHU HERITAGE · AI CULTURAL JOURNEY', heroTitle: 'Jingchu Heritage', heroTagline: 'Beyond seeing. Begin understanding.', online: 'Digital heritage connected',
    guide: 'What would you like to discover?', guideIntro: 'I’m Chuchu, your heritage guide. Discover not only how objects look, but what they mean.', guideStatus: 'AI culture guide', guideHint: 'Ask about craft, meaning or research', inputHint: 'Ask about Jingchu heritage…', ask: 'Send question',
    quick1: 'How to appreciate celadon?', quick2: 'Why two tones from one bell?', quick3: 'I need research material',
    choose: 'Choose your experience', chooseHint: 'Four ways into Jingchu',
    featureAI: 'AI Storytelling', featureAISub: 'Hear the object’s story', featureRestore: 'AI Restoration', featureRestoreSub: 'Bring memories back', featureVR: 'Virtual 3D Museum', featureVRSub: 'Step into living culture', featureMaster: 'Meet the Masters', featureMasterSub: 'Craft, patience, devotion',
    currentView: 'Now exploring · Virtual 3D Museum', digitalTwin: 'Digital interpretation', dragHint: 'Drag to rotate · Scroll to zoom', reset: 'Reset view', fullscreen: 'Fullscreen',
    cultureMeaning: 'Cultural meaning', listen: 'Listen', stop: 'Stop narration', postcard: 'AI Postcard', masters: 'Meet the masters',
    youth: 'Playful discovery', scholar: 'Deep research', global: 'Borderless learning', viewResearch: 'Research archive', artifactInfo: 'Digital object record', craft: 'Craft & material', collection: 'Digital archive', close: 'Close',
  },
  ja: {
    navExplore: '探索', navArchive: '非遗図鑑', navResearch: '研究資料', heroEyebrow: 'JINGCHU HERITAGE · AI CULTURAL JOURNEY', heroTitle: '荊楚の無形文化遺産', heroTagline: '見ることから、理解することへ', online: 'デジタル文化に接続',
    guide: 'どの文化遺産を知りたいですか？', guideIntro: '案内役の楚楚です。造形だけでなく、器物に込められた文化もご案内します。', guideStatus: 'AI 文化ガイド', guideHint: '工芸・意味・研究資料を質問できます', inputHint: '荊楚文化について質問…', ask: '送信',
    quick1: '青磁の鑑賞方法', quick2: '編鐘が二音を持つ理由', quick3: '研究資料がほしい',
    choose: '体験を選ぶ', chooseHint: '四つの方法で荊楚へ', featureAI: 'AI スマート解説', featureAISub: '器物の物語を聴く', featureRestore: 'AI 映像修復', featureRestoreSub: '記憶を鮮やかに', featureVR: 'バーチャル 3D 博物館', featureVRSub: '文化の現場へ', featureMaster: '伝承者の記録', featureMasterSub: '匠の技と想い',
    currentView: '現在の体験・3D 博物館', digitalTwin: 'デジタル復元', dragHint: 'ドラッグで回転・スクロールで拡大', reset: '視点をリセット', fullscreen: '全画面', cultureMeaning: '文化的な意味', listen: '解説を聴く', stop: '解説を停止', postcard: 'AI 絵葉書', masters: '伝承者の記録',
    youth: '若者の楽しい探索', scholar: '研究者のための資料', global: '言語を越えた学び', viewResearch: '研究資料を見る', artifactInfo: 'デジタル文化財カード', craft: '工芸と素材', collection: 'デジタルアーカイブ', close: '閉じる',
  },
  ko: {
    navExplore: '탐험', navArchive: '무형유산 도감', navResearch: '연구 자료', heroEyebrow: 'JINGCHU HERITAGE · AI CULTURAL JOURNEY', heroTitle: '형초 무형문화유산', heroTagline: '보는 것에서 이해하는 것으로', online: '디지털 문화맥 연결됨',
    guide: '어떤 문화유산을 만나볼까요?', guideIntro: '안내자 초초입니다. 유물의 모습뿐 아니라 그 속에 담긴 문화까지 함께 읽어드립니다.', guideStatus: 'AI 문화 안내', guideHint: '공예, 의미, 연구 자료를 물어보세요', inputHint: '형초 문화유산에 대해 질문…', ask: '질문 본내기',
    quick1: '청자 감상법', quick2: '편종이 두 음을 내는 이유', quick3: '연구 자료가 필요해요',
    choose: '체험 방식 선택', chooseHint: '형초를 만나는 네 가지 방법', featureAI: 'AI 스마트 해설', featureAISub: '유물의 이야기 듣기', featureRestore: 'AI 영상 복원', featureRestoreSub: '기억에 빛을 더하다', featureVR: '가상 3D 박물관', featureVRSub: '문화 현장 속으로', featureMaster: '장인의 기록', featureMasterSub: '장인의 손과 마음',
    currentView: '현재 체험 · 가상 3D 박물관', digitalTwin: '디지털 복원', dragHint: '드래그 회전 · 스크롤 확대', reset: '시점 초기화', fullscreen: '전체 화면', cultureMeaning: '문화적 의미', listen: '해설 듣기', stop: '해설 중지', postcard: 'AI 엽서', masters: '장인의 기록',
    youth: '청년의 재미있는 탐험', scholar: '연구자를 위한 자료', global: '경계 없는 배움', viewResearch: '연구 자료 보기', artifactInfo: '디지털 유물 자료 카드', craft: '공예와 재질', collection: '디지털 아카이브', close: '닫기',
  },
  de: {
    navExplore: 'Entdecken', navArchive: 'Archiv', navResearch: 'Forschung', heroEyebrow: 'JINGCHU HERITAGE · AI CULTURAL JOURNEY', heroTitle: 'Jingchu-Kulturerbe', heroTagline: 'Nicht nur sehen. Verstehen.', online: 'Digitales Erbe verbunden',
    guide: 'Was möchten Sie entdecken?', guideIntro: 'Ich bin Chuchu. Ich zeige nicht nur Objekte, sondern auch ihre kulturelle Bedeutung.', guideStatus: 'KI-Kulturführerin', guideHint: 'Fragen Sie nach Handwerk, Bedeutung oder Forschung', inputHint: 'Frage zum Jingchu-Erbe…', ask: 'Frage senden',
    quick1: 'Seladon verstehen', quick2: 'Warum zwei Glockentöne?', quick3: 'Ich brauche Forschungsdaten',
    choose: 'Erlebnis wählen', chooseHint: 'Vier Wege nach Jingchu', featureAI: 'KI-Erzählung', featureAISub: 'Geschichten hören', featureRestore: 'KI-Restaurierung', featureRestoreSub: 'Erinnerungen beleben', featureVR: 'Virtuelles 3D-Museum', featureVRSub: 'Kultur hautnah', featureMaster: 'Meister erleben', featureMasterSub: 'Handwerk und Hingabe',
    currentView: 'Aktuell · Virtuelles 3D-Museum', digitalTwin: 'Digitale Interpretation', dragHint: 'Ziehen zum Drehen · Scrollen zum Zoomen', reset: 'Ansicht zurücksetzen', fullscreen: 'Vollbild', cultureMeaning: 'Kulturelle Bedeutung', listen: 'Erklärung hören', stop: 'Wiedergabe stoppen', postcard: 'KI-Postkarte', masters: 'Meister erleben',
    youth: 'Spielerisch entdecken', scholar: 'Vertieft forschen', global: 'Grenzenlos lernen', viewResearch: 'Forschungsarchiv', artifactInfo: 'Digitaler Objektdatensatz', craft: 'Handwerk & Material', collection: 'Digitales Archiv', close: 'Schließen',
  },
}

export const answerKnowledge = [
  {
    keywords: ['青瓷', 'celadon', '青磁', '청자', 'seladon', '欣赏', 'appreciate'],
    answers: {
      zh: '欣赏青瓷可以从“形、釉、纹”三层入手：先看器物的轮廓比例，再看青釉在光线下由深至浅的变化，最后寻找莲瓣纹的秩序。它不只是“好看”，更体现了顺应自然、含蓄清雅的东方审美。',
      en: 'Appreciate celadon through form, glaze and motif: observe its silhouette, the shifting depth of green under light, then the rhythm of lotus petals. Its beauty reflects a restrained aesthetic of harmony with nature.',
      ja: '青磁は「形・釉・文様」から鑑賞します。輪郭、光による青釉の変化、蓮弁紋の秩序を順に見ると、自然と調和する東洋の美意識が理解できます。',
      ko: '청자는 형태, 유약, 문양의 세 층위로 감상해 보세요. 윤곽과 빛에 따라 변하는 청록색, 연꽃 문양의 질서에서 자연과 조화를 이루는 동양 미학을 발견할 수 있습니다.',
      de: 'Betrachten Sie Form, Glasur und Motiv: Silhouette, wechselnde Grüntöne im Licht und den Rhythmus der Lotosblätter. Dahinter steht eine Ästhetik der Naturnähe und Zurückhaltung.',
    },
  },
  {
    keywords: ['编钟', '一钟双音', 'bell', '編鐘', '편종', 'glocken', 'two tones'],
    answers: {
      zh: '编钟的“合瓦形”横截面像两片瓦相合，钟体不同位置的振动方式不同。敲击正鼓部与侧鼓部，会激发两种主要振动模式，因此能发出两个不同音高。这是声学知识与青铜铸造技术的高度结合。',
      en: 'A bianzhong has an almond-like cross-section. Striking its central and side striking zones excites two different vibration modes, producing two pitches. It combines acoustic knowledge with highly developed bronze casting.',
      ja: '編鐘の合瓦形断面により、正鼓部と側鼓部を打つと異なる振動様式が生じ、二つの音高になります。音響知識と青銅鋳造技術の結晶です。',
      ko: '편종의 특수한 단면은 타격 위치에 따라 서로 다른 진동 방식을 만들어 두 가지 음높이를 냅니다. 음향 지식과 청동 주조 기술이 결합된 결과입니다.',
      de: 'Der mandelförmige Querschnitt erzeugt je nach Anschlagpunkt zwei Schwingungsmodi und damit zwei Tonhöhen – akustisches Wissen verbunden mit Bronzegießkunst.',
    },
  },
  {
    keywords: ['研究', '学术', '资料', 'research', '研究資料', '연구', 'forschung'],
    answers: {
      zh: '研究模式为每件数字样本整理工艺、材质、尺寸、文化释义和档案编号。你可以点击底部“学者深度研究”进入资料卡，并导出结构化 JSON 资料。模型均明确标注为数字演绎，便于与实物档案区分。',
      en: 'Research mode provides craft, material, dimensions, cultural context and archive IDs. Open the research archive below to export structured JSON records. Digital interpretations are clearly distinguished from physical collection records.',
      ja: '研究モードでは工芸、素材、寸法、文化的意味、档案番号を整理し、JSONで出力できます。デジタル復元と実物資料を明確に区別しています。',
      ko: '연구 모드는 공예, 재질, 크기, 문화적 의미와 자료 번호를 제공하며 JSON으로 남출할 수 있습니다. 디지털 복원과 실물 자료를 명확히 구분합니다.',
      de: 'Der Forschungsmodus bündelt Handwerk, Material, Maße und Kontext. Datensätze lassen sich als JSON exportieren; digitale Interpretationen sind klar gekennzeichnet.',
    },
  },
  {
    keywords: ['漆', 'lacquer', '漆器', '칠기', 'lack'],
    answers: {
      zh: '楚式漆器的魅力来自“层层时间的叠加”。天然大漆每髹涂一层，都要阴干、打磨，再进入下一层。朱红与黑色的对比、舒展的云气纹，让实用器物同时成为承载楚人想象力的艺术。',
      en: 'Chu lacquerware is built through layers of time. Each coat of natural lacquer must dry and be polished before the next. Vermilion-black contrasts and sweeping clouds turn useful vessels into expressions of Chu imagination.',
      ja: '楚式漆器は天然漆の塗布、陰干し、研磨を重ねて生まれます。朱黒の対比と伸びやかな雲気文が、実用器を楚人の想像力を宿す芸術へ高めます。',
      ko: '초식 칠기는 옻칠을 바르고 말리고 연마하는 시간의 축적으로 완성됩니다. 주홍과 흑색, 구름 문양은 실용 기물에 초나라 사람들의 상상력을 담습니다.',
      de: 'Chu-Lack entsteht durch viele Schichten, Trocknen und Polieren. Rot-Schwarz-Kontraste und Wolkenmuster machen Gebrauchsgefäße zu Kunstwerken.',
    },
  },
]

export const fallbackAnswer: LocalText = {
  zh: '这个问题值得继续探索。你可以先选择右侧的青瓷、编钟或漆器，我会从工艺、纹样和文化寓意三个层面为你讲解；也可以点击下方推荐问题继续。',
  en: 'Let’s explore that together. Choose celadon, bells or lacquerware, and I’ll explain their craft, motifs and cultural meaning. You can also try one of the suggested questions.',
  ja: '青磁・編鐘・漆器を選ぶと、工芸、文様、文化的意味から解説します。下のおすすめ質問もお試しください。',
  ko: '청자, 편종, 칠기를 선택하면 공예와 문양, 문화적 의미를 설명해 드립니다. 아래 추천 질문도 이용해 보세요.',
  de: 'Wählen Sie Seladon, Glocken oder Lackkunst. Ich erkläre Handwerk, Motive und kulturelle Bedeutung – oder nutzen Sie eine Frageempfehlung.',
}
