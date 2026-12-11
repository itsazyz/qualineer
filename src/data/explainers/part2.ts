import type { Explainer } from "../explainers";

// Tools 19–36 of the catalog.
export const PART2: Record<string, Explainer> = {
  tree: {
    what: {
      en: "A diagram that breaks a broad goal into smaller and smaller pieces until each branch ends in a concrete action someone can own.",
      ar: "مخطط يجزّئ هدفًا عامًا إلى أجزاء أصغر فأصغر حتى ينتهي كل فرع بإجراء محدد يمكن أن يتولاه شخص.",
    },
    gives: {
      en: "The drawn tree, the number of levels and actionable items, branches with only one sub-item (often a sign of a gap), and actions without an owner.",
      ar: "الشجرة مرسومة، وعدد المستويات والبنود القابلة للتنفيذ، والفروع التي ليس لها إلا عنصر فرعي واحد (وغالبًا تدل على نقص)، والإجراءات التي ليس لها مسؤول.",
    },
    example: {
      en: "\"Cut warranty claims by 30%\" splits into design, process control and field feedback, ending in six actions; one has no owner yet.",
      ar: "\"خفض مطالبات الضمان 30%\" يتفرع إلى التصميم وضبط العملية والتغذية الراجعة من الميدان، وينتهي بستة إجراءات أحدها بلا مسؤول بعد.",
    },
  },
  matrix: {
    what: {
      en: "A grid that crosses two lists — for example customer needs against process steps — and marks how strongly each pair is related, so gaps and overloads become visible.",
      ar: "جدول يقاطع قائمتين، مثل احتياجات العملاء مقابل خطوات العملية، ويحدد قوة العلاقة بين كل زوج، فتظهر الفجوات والأحمال الزائدة.",
    },
    gives: {
      en: "The matrix as a heat map, the most connected item in each list, items with no relationship at all, and the number of links.",
      ar: "المصفوفة كخريطة حرارية، والعنصر الأكثر ارتباطًا في كل قائمة، والعناصر التي لا ترتبط بأي شيء، وعدد الروابط.",
    },
    example: {
      en: "Six quality requirements against five departments: \"traceability\" links to nobody — a gap found before the audit did.",
      ar: "ستة متطلبات جودة مقابل خمسة أقسام: \"التتبع\" لا يرتبط بأي قسم، فجوة اكتُشفت قبل أن يكتشفها التدقيق.",
    },
  },
  "prioritization-matrix": {
    what: {
      en: "A table for choosing between options against weighted criteria: each option is scored on each criterion, scores are multiplied by the weights and added up, so the choice is reasoned rather than argued.",
      ar: "جدول للمفاضلة بين خيارات وفق معايير موزونة: يُقيَّم كل خيار في كل معيار، وتُضرب الدرجات في الأوزان وتُجمع، فيصبح الاختيار مبررًا لا مجرد نقاش.",
    },
    gives: {
      en: "Weighted totals ranking the options, the winner and its lead over the second, a chart of scores by criterion, and a note when the result is too close to call.",
      ar: "مجاميع موزونة ترتب الخيارات، والخيار الفائز وفارقه عن الثاني، ومخططًا للدرجات حسب المعيار، وملاحظة عندما تكون النتيجة متقاربة جدًا.",
    },
    example: {
      en: "Three improvement projects scored on cost, impact and speed: the label-printer upgrade wins by 18%, mainly on speed.",
      ar: "ثلاثة مشاريع تحسين قُيّمت بالتكلفة والأثر والسرعة: ترقية طابعة الملصقات تفوز بفارق 18%، ومعظمه من السرعة.",
    },
  },
  pdpc: {
    what: {
      en: "The Process Decision Program Chart: you take a plan, ask \"what could go wrong at each step?\", and write a countermeasure for each risk before starting. A planning tool for anticipating problems in a new or risky plan.",
      ar: "مخطط برنامج قرارات العملية: تأخذ خطة، وتسأل عند كل خطوة \"ما الذي قد يسوء هنا؟\"، وتكتب إجراءً مضادًا لكل خطر قبل البدء. أداة تخطيط لتوقع المشكلات في خطة جديدة أو محفوفة بالمخاطر.",
    },
    gives: {
      en: "Step-by-step guidance for building the chart with your team. This tool has no calculation; use the tree diagram or the risk matrix here to record and rank the risks you find.",
      ar: "إرشادًا خطوة بخطوة لبناء المخطط مع فريقك. لا تحتوي هذه الأداة على حسابات، واستخدم هنا المخطط الشجري أو مصفوفة المخاطر لتسجيل المخاطر التي تجدها وترتيبها.",
    },
    example: {
      en: "Moving a production line over a weekend: for the step \"reconnect utilities\" the risk is a missing electrician, the countermeasure a booked contractor on standby.",
      ar: "نقل خط إنتاج خلال عطلة نهاية الأسبوع: في خطوة \"إعادة توصيل المرافق\" الخطر غياب الكهربائي، والإجراء المضاد مقاول محجوز في وضع الاستعداد.",
    },
  },
  "arrow-diagram": {
    what: {
      en: "A network of project activities showing which must finish before others can start. Adding durations reveals the critical path: the chain of activities that sets the project's end date, where any delay delays everything.",
      ar: "شبكة أنشطة المشروع توضح ما يجب أن ينتهي قبل بدء غيره. بإضافة المدد يظهر المسار الحرج: سلسلة الأنشطة التي تحدد تاريخ انتهاء المشروع، وأي تأخير فيها يؤخر كل شيء.",
    },
    gives: {
      en: "The project duration, the critical path, the slack (float) of every other activity, and a schedule chart with the critical activities in red.",
      ar: "مدة المشروع، والمسار الحرج، ومقدار السماح لكل نشاط آخر، ومخطط جدول زمني تظهر فيه الأنشطة الحرجة بالأحمر.",
    },
    example: {
      en: "Mould transfer with 9 activities: 34 days, critical path through tool repair and trial runs. Paperwork has 8 days of float, so it can wait.",
      ar: "نقل قالب بـ9 أنشطة: 34 يومًا، والمسار الحرج يمر بإصلاح القالب والتشغيل التجريبي. الأعمال الورقية لديها سماح 8 أيام فيمكنها الانتظار.",
    },
  },
  swot: {
    what: {
      en: "A four-box summary of where you stand: Strengths and Weaknesses inside the organisation, Opportunities and Threats outside it. It frames strategy discussions on one page.",
      ar: "ملخص من أربعة مربعات لموقعك: نقاط القوة والضعف داخل المنظمة، والفرص والتهديدات خارجها. يضع نقاشات الاستراتيجية في صفحة واحدة.",
    },
    gives: {
      en: "Your items in the four quadrants, the count and weight of each quadrant, the highest-rated items, and quadrants left empty.",
      ar: "عناصرك في المربعات الأربعة، وعدد العناصر ووزن كل مربع، والعناصر الأعلى تقييمًا، والمربعات الفارغة.",
    },
    example: {
      en: "A small plastics plant: strong on fast changeovers, weak on documentation, opportunity in local-content rules, threat from resin prices.",
      ar: "مصنع بلاستيك صغير: قوي في سرعة تغيير القوالب، ضعيف في التوثيق، أمامه فرصة في متطلبات المحتوى المحلي، ويهدده ارتفاع أسعار الحبيبات.",
    },
  },
  pestle: {
    what: {
      en: "A checklist of six outside forces that can affect a business or project: Political, Economic, Social, Technological, Legal and Environmental.",
      ar: "قائمة تحقق بست قوى خارجية قد تؤثر في عمل أو مشروع: السياسية والاقتصادية والاجتماعية والتقنية والقانونية والبيئية.",
    },
    gives: {
      en: "Your factors grouped under the six headings, the weight of each heading, the strongest factors, and headings nobody has considered.",
      ar: "عواملك مجمّعة تحت العناوين الستة، ووزن كل عنوان، وأقوى العوامل، والعناوين التي لم يتناولها أحد.",
    },
    example: {
      en: "Before a new product launch: new packaging-waste law (Legal) and energy prices (Economic) score highest; nobody had listed Social factors.",
      ar: "قبل إطلاق منتج جديد: قانون نفايات التغليف الجديد (قانوني) وأسعار الطاقة (اقتصادي) الأعلى تقييمًا، ولم يذكر أحد العوامل الاجتماعية.",
    },
  },
  "porter-five-forces": {
    what: {
      en: "A look at the five pressures that shape competition in a market: rivals, new entrants, substitutes, the power of buyers and the power of suppliers.",
      ar: "نظرة إلى الضغوط الخمسة التي تشكّل المنافسة في السوق: المنافسون الحاليون، والداخلون الجدد، والبدائل، وقوة المشترين، وقوة الموردين.",
    },
    gives: {
      en: "Your observations under each force, an intensity score per force, the strongest pressure, and the average pressure on the market.",
      ar: "ملاحظاتك تحت كل قوة، ودرجة شدة لكل قوة، وأقوى ضغط، ومتوسط الضغط على السوق.",
    },
    example: {
      en: "Contract packaging market: buyer power is highest (three customers make 70% of sales), new entrants lowest.",
      ar: "سوق التعبئة بالتعاقد: قوة المشترين هي الأعلى (ثلاثة عملاء يمثلون 70% من المبيعات)، والداخلون الجدد الأقل.",
    },
  },
  sipoc: {
    what: {
      en: "A one-page outline of a process: Suppliers, Inputs, the Process in 4–7 high-level steps, Outputs and Customers. Teams use it to agree on scope before improving anything.",
      ar: "مخطط من صفحة واحدة للعملية: الموردون، والمدخلات، والعملية في 4 إلى 7 خطوات عامة، والمخرجات، والعملاء. تستخدمه الفرق للاتفاق على النطاق قبل تحسين أي شيء.",
    },
    gives: {
      en: "The five SIPOC columns filled in, a count per column, empty columns, and a check that the process is described at the right level of detail.",
      ar: "أعمدة SIPOC الخمسة مملوءة، وعدد العناصر في كل عمود، والأعمدة الفارغة، وفحصًا لمستوى التفصيل المناسب في وصف العملية.",
    },
    example: {
      en: "Bracket production: steel and paint suppliers, coils and drawings in, blank–stamp–weld–paint–pack, painted brackets and reports out, to the assembly plant.",
      ar: "إنتاج الحوامل: موردو الصلب والطلاء، ولفائف ورسومات تدخل، ثم قص وكبس ولحام وطلاء وتغليف، وتخرج حوامل مطلية وتقارير إلى مصنع التجميع.",
    },
  },
  turtle: {
    what: {
      en: "A process description shaped like a turtle: the process in the body, inputs and outputs at head and tail, and four legs for resources, people, methods and measures. Auditors use it to understand any process quickly.",
      ar: "وصف للعملية على شكل سلحفاة: العملية في الجسم، والمدخلات والمخرجات في الرأس والذيل، وأربع أرجل للموارد والأفراد والطرق والمقاييس. يستخدمه المدققون لفهم أي عملية بسرعة.",
    },
    gives: {
      en: "The seven turtle elements filled in, missing elements highlighted, and how complete the description is.",
      ar: "عناصر السلحفاة السبعة مملوءة، مع إبراز العناصر الناقصة ومدى اكتمال الوصف.",
    },
    example: {
      en: "Incoming inspection: inputs are deliveries with certificates; resources calipers and a CMM; method WI-12; measures are lead time and escaped defects.",
      ar: "فحص الاستلام: المدخلات شحنات مع شهادات، والموارد قدمات وجهاز قياس ثلاثي، والطريقة تعليمات العمل 12، والمقاييس زمن الفحص والعيوب المتسربة.",
    },
  },
  benchmarking: {
    what: {
      en: "Comparing your performance numbers with a reference — a sister plant, a competitor or a best-in-class figure — to see where you lag and by how much.",
      ar: "مقارنة أرقام أدائك بمرجع، كمصنع شقيق أو منافس أو أفضل رقم في الصناعة، لمعرفة أين تتأخر وبكم.",
    },
    gives: {
      en: "The gap for every metric (taking into account whether higher or lower is better), metrics at par, ahead and behind, and a chart of the gaps.",
      ar: "الفجوة في كل مقياس (مع مراعاة هل الأعلى أفضل أم الأدنى)، والمقاييس المساوية والمتقدمة والمتأخرة، ومخططًا للفجوات.",
    },
    example: {
      en: "Six KPIs against the group's best plant: OEE 14 points behind, scrap at par, changeover twice as long — changeover becomes the focus.",
      ar: "ستة مؤشرات مقارنة بأفضل مصنع في المجموعة: الفعالية الكلية متأخرة 14 نقطة، والهالك مساوٍ، وزمن تغيير القالب ضعف المرجع، فيصبح التغيير محور العمل.",
    },
  },
  "voc-surveys": {
    what: {
      en: "Analysis of customer survey answers on a rating scale (1–5, 1–7 or 1–10) to hear the \"voice of the customer\": what they rate well, what they rate poorly, and how spread the opinions are.",
      ar: "تحليل إجابات استبيانات العملاء على مقياس تقييم (1–5 أو 1–7 أو 1–10) لسماع \"صوت العميل\": ما الذي يقيّمونه جيدًا، وما الذي يقيّمونه سيئًا، ومدى تباين الآراء.",
    },
    gives: {
      en: "Average and top-2-box share per question, the distribution of answers, the best and worst rated questions, and the number of respondents.",
      ar: "المتوسط ونسبة أعلى درجتين لكل سؤال، وتوزيع الإجابات، والأسئلة الأعلى والأدنى تقييمًا، وعدد المستجيبين.",
    },
    example: {
      en: "40 customers rate delivery, quality and support: quality scores 82% top-2-box, delivery only 45%. Delivery is the complaint to address.",
      ar: "40 عميلًا يقيّمون التسليم والجودة والدعم: الجودة 82% في أعلى درجتين، والتسليم 45% فقط، فالتسليم هو ما يجب معالجته.",
    },
  },
  kano: {
    what: {
      en: "A survey method that sorts product features by how customers react to having them and to missing them: must-haves, performance features, delighters and features nobody cares about.",
      ar: "طريقة استبيان تصنّف خصائص المنتج حسب رد فعل العملاء على وجودها وعلى غيابها: أساسيات لا غنى عنها، وخصائص أداء، ومبهجات، وخصائص لا يهتم بها أحد.",
    },
    gives: {
      en: "The Kano category of every feature, better/worse coefficients showing how much each adds or costs satisfaction, and a diagram to decide what to build first.",
      ar: "فئة كانو لكل خاصية، ومعاملات الرضا وعدم الرضا التي توضح كم تضيف كل خاصية أو تنقص، ومخططًا لتقرير ما يُبنى أولًا.",
    },
    example: {
      en: "Five features of a storage box: the snap lid is a must-have, stackability a performance feature, a label window a delighter.",
      ar: "خمس خصائص لصندوق تخزين: الغطاء المحكم أساسي، وقابلية التكديس خاصية أداء، ونافذة الملصق مُبهجة.",
    },
  },
  "5-whys": {
    what: {
      en: "Asking \"why?\" repeatedly — usually about five times — starting from the problem, each answer becoming the next question, until you reach a cause you can actually fix.",
      ar: "طرح سؤال \"لماذا؟\" مرارًا، نحو خمس مرات عادةً، بدءًا من المشكلة، وكل إجابة تصبح السؤال التالي، حتى تصل إلى سبب يمكن إصلاحه فعلًا.",
    },
    gives: {
      en: "The chain of whys drawn from symptom to root cause, which answers are backed by evidence, the root cause, and a warning if the chain stops at a person instead of a system.",
      ar: "سلسلة الأسئلة مرسومة من العَرَض إلى السبب الجذري، والإجابات المدعومة بأدلة، والسبب الجذري، وتنبيهًا إذا توقفت السلسلة عند شخص بدل نظام.",
    },
    example: {
      en: "Machine stopped → fuse blew → overload → bearing not lubricated → no lubrication schedule for this machine. The fix is the schedule, not the fuse.",
      ar: "توقفت الآلة ← احترق المصهر ← حمل زائد ← المحمل غير مشحم ← لا يوجد جدول تشحيم لهذه الآلة. الحل هو الجدول وليس المصهر.",
    },
  },
  fta: {
    what: {
      en: "A top-down diagram of how a serious failure (the top event) can happen through combinations of smaller failures joined by AND and OR gates. With probabilities, it estimates how likely the top event is.",
      ar: "مخطط من الأعلى إلى الأسفل يوضح كيف يمكن أن يقع عطل خطير (الحدث العلوي) من تركيبات أعطال أصغر مربوطة ببوابات \"و\" و\"أو\". مع الاحتمالات يقدّر مدى احتمال وقوع الحدث العلوي.",
    },
    gives: {
      en: "The drawn fault tree, the top-event probability, the minimal cut sets (smallest combinations that cause the failure), single points of failure, and which basic events matter most.",
      ar: "شجرة الأعطال مرسومة، واحتمال الحدث العلوي، ومجموعات القطع الدنيا (أصغر التركيبات التي تسبب العطل)، ونقاط العطل المنفردة، والأحداث الأساسية الأكثر أهمية.",
    },
    example: {
      en: "\"Press runs with guard open\": one single-point failure (interlock switch) dominates the probability, so a second switch is added.",
      ar: "\"المكبس يعمل والواقي مفتوح\": نقطة عطل منفردة واحدة (مفتاح التعشيق) تهيمن على الاحتمال، فيُضاف مفتاح ثانٍ.",
    },
  },
  eta: {
    what: {
      en: "A forward-looking diagram that starts from one initiating event (a leak, a power cut) and follows what happens as each safety barrier works or fails, ending in the possible outcomes and how often each is expected.",
      ar: "مخطط استشرافي يبدأ من حدث أولي واحد (تسرب، انقطاع كهرباء) ويتتبع ما يحدث عندما ينجح كل حاجز أمان أو يفشل، وينتهي بالنتائج المحتملة وتكرار كل منها المتوقع.",
    },
    gives: {
      en: "Every outcome path with its expected frequency, the frequency of the worst case (all barriers fail), the share of events fully controlled, and a chart of outcomes.",
      ar: "كل مسار نتيجة مع تكراره المتوقع، وتكرار أسوأ حالة (فشل كل الحواجز)، ونسبة الأحداث المسيطر عليها كليًا، ومخططًا للنتائج.",
    },
    example: {
      en: "Hydraulic leak 2 times a year, with detection, shut-off and bunding: the worst case is expected once in 1,250 years.",
      ar: "تسرب هيدروليكي مرتين في السنة مع الكشف والإغلاق وحوض الاحتواء: أسوأ حالة متوقعة مرة كل 1250 سنة.",
    },
  },
  "8d": {
    what: {
      en: "An eight-discipline problem-solving method used for customer complaints and serious defects: form a team, describe the problem, contain it, find the root cause, choose and verify a fix, implement it, prevent recurrence, and recognise the team.",
      ar: "منهجية من ثماني مراحل لحل المشكلات تُستخدم في شكاوى العملاء والعيوب الجسيمة: تشكيل فريق، ووصف المشكلة، واحتواؤها، وإيجاد السبب الجذري، واختيار الحل والتحقق منه، وتنفيذه، ومنع تكراره، وتقدير الفريق.",
    },
    gives: {
      en: "Progress through the eight disciplines, completion per stage, overdue actions, the current stage, and actions without an owner or date.",
      ar: "التقدم عبر المراحل الثماني، ونسبة الإنجاز لكل مرحلة، والإجراءات المتأخرة، والمرحلة الحالية، والإجراءات التي بلا مسؤول أو تاريخ.",
    },
    example: {
      en: "Customer complaint about cracked housings: containment done (D3), root cause found (D4), the permanent fix (D6) is overdue by a week.",
      ar: "شكوى عميل من تشقق الغلاف: الاحتواء منجز (D3)، والسبب الجذري معروف (D4)، والحل الدائم (D6) متأخر أسبوعًا.",
    },
  },
  brainstorming: {
    what: {
      en: "A group session to produce as many ideas as possible in a short time, without judging them, then group and vote on the best.",
      ar: "جلسة جماعية لإنتاج أكبر عدد من الأفكار في وقت قصير دون الحكم عليها، ثم تجميعها والتصويت على أفضلها.",
    },
    gives: {
      en: "Your ideas organised by theme, vote totals, the top ideas, and duplicates spotted.",
      ar: "أفكارك منظمة حسب المحور، ومجموع الأصوات، وأفضل الأفكار، والأفكار المكررة.",
    },
    example: {
      en: "25 ideas to cut changeover time: quick-release clamps and a pre-heating station get the most votes.",
      ar: "25 فكرة لتقليل زمن تغيير القالب: المشابك سريعة الفك ومحطة التسخين المسبق حصلتا على أكثر الأصوات.",
    },
  },
};
