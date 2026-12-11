import type { Explainer } from "../explainers";

// Tools 37–54 of the catalog.
export const PART3: Record<string, Explainer> = {
  "brainwriting-635": {
    what: {
      en: "Silent brainstorming: 6 people each write 3 ideas in 5 minutes, then pass the sheet on so the next person builds on them, for six rounds. Quiet people contribute as much as loud ones.",
      ar: "عصف ذهني صامت: يكتب 6 أشخاص كلٌ منهم 3 أفكار في 5 دقائق، ثم يمرر الورقة ليبني عليها التالي، لست جولات. يساهم الهادئون بقدر المتحدثين.",
    },
    gives: {
      en: "All ideas by round and participant, participation balance, vote totals and the top ideas.",
      ar: "كل الأفكار حسب الجولة والمشارك، وتوازن المشاركة، ومجموع الأصوات، وأفضل الأفكار.",
    },
    example: {
      en: "Six engineers produce 90 ideas for reducing packaging waste in 30 minutes; round-4 ideas, built on others, score highest.",
      ar: "ستة مهندسين ينتجون 90 فكرة لتقليل هدر التغليف في 30 دقيقة، وأفكار الجولة الرابعة المبنية على أفكار سابقة حصلت على أعلى تقييم.",
    },
  },
  "six-thinking-hats": {
    what: {
      en: "A structured discussion where everyone looks at an idea through the same \"hat\" at the same time: facts (white), feelings (red), risks (black), benefits (yellow), new ideas (green) and process (blue).",
      ar: "نقاش منظم ينظر فيه الجميع إلى الفكرة من خلال \"القبعة\" نفسها في الوقت نفسه: الحقائق (الأبيض)، والمشاعر (الأحمر)، والمخاطر (الأسود)، والفوائد (الأصفر)، والأفكار الجديدة (الأخضر)، وإدارة النقاش (الأزرق).",
    },
    gives: {
      en: "The points raised under each hat, hats with little or no input, and the balance between risks and benefits.",
      ar: "النقاط المطروحة تحت كل قبعة، والقبعات ذات المساهمة القليلة أو المعدومة، والتوازن بين المخاطر والفوائد.",
    },
    example: {
      en: "Discussing a move to 12-hour shifts: many black-hat risks, few yellow-hat benefits, no green-hat alternatives yet.",
      ar: "مناقشة الانتقال إلى ورديات 12 ساعة: مخاطر كثيرة تحت القبعة السوداء، وفوائد قليلة تحت الصفراء، ولا بدائل تحت الخضراء بعد.",
    },
  },
  "risk-matrix": {
    what: {
      en: "A grid that rates each risk by how likely it is and how bad it would be, so the risks in the red corner get attention first.",
      ar: "جدول يقيّم كل خطر حسب احتمال وقوعه وشدة أثره، فتحظى المخاطر في الزاوية الحمراء بالاهتمام أولًا.",
    },
    gives: {
      en: "Each risk placed on the likelihood × severity grid, its score and level (low to critical), the highest risks, and high risks without a mitigation or owner.",
      ar: "كل خطر موضوع على جدول الاحتمال × الشدة، ودرجته ومستواه (من منخفض إلى حرج)، وأعلى المخاطر، والمخاطر العالية التي بلا إجراء تخفيف أو مسؤول.",
    },
    example: {
      en: "Twelve risks in a new-line project: two critical (single resin supplier, untested mould), one of them without an owner.",
      ar: "اثنا عشر خطرًا في مشروع خط جديد: اثنان حرجان (مورد حبيبات وحيد، وقالب غير مُختبر)، أحدهما بلا مسؤول.",
    },
  },
  dfmea: {
    what: {
      en: "Design Failure Mode and Effects Analysis: before a product is released, the team lists how each part of the design could fail, the effect on the customer, the cause, and the controls, rating severity, occurrence and detection from 1 to 10.",
      ar: "تحليل أنماط الفشل وآثارها في التصميم: قبل إطلاق المنتج يسرد الفريق كيف يمكن أن يفشل كل جزء في التصميم، وأثر ذلك على العميل، وسببه، وضوابطه، مع تقييم الشدة والحدوث والاكتشاف من 1 إلى 10.",
    },
    gives: {
      en: "The risk priority number (RPN) for each failure mode, the top risks, items above your threshold or with high severity, priority rows without an action, and a severity × occurrence map.",
      ar: "رقم أولوية المخاطر (RPN) لكل نمط فشل، وأعلى المخاطر، والبنود فوق العتبة أو ذات الشدة العالية، والصفوف ذات الأولوية التي بلا إجراء، وخريطة الشدة × الحدوث.",
    },
    example: {
      en: "A new snap-fit cap: \"latch cracks at low temperature\" has severity 8 and RPN 224, the highest — a cold-impact test is added before launch.",
      ar: "غطاء جديد بنظام الكبس: \"تشقق المزلاج في الحرارة المنخفضة\" شدته 8 وRPN يساوي 224 وهو الأعلى، فيُضاف اختبار صدم بارد قبل الإطلاق.",
    },
  },
  pfmea: {
    what: {
      en: "Process Failure Mode and Effects Analysis: the same method as DFMEA, applied to each step of the manufacturing or service process — how the step could go wrong, why, and how you would catch it.",
      ar: "تحليل أنماط الفشل وآثارها في العملية: المنهجية نفسها لتحليل التصميم لكن على كل خطوة في عملية التصنيع أو الخدمة، كيف قد تسوء الخطوة ولماذا وكيف ستُكتشف.",
    },
    gives: {
      en: "RPN for each failure mode, the highest process risks, rows above threshold or with high severity, priority rows without an action, and a severity × occurrence map.",
      ar: "رقم أولوية المخاطر لكل نمط فشل، وأعلى مخاطر العملية، والصفوف فوق العتبة أو ذات الشدة العالية، والصفوف ذات الأولوية التي بلا إجراء، وخريطة الشدة × الحدوث.",
    },
    example: {
      en: "Assembly line: \"wrong screw torque\" scores RPN 180 because detection is only visual; a torque-controlled driver is planned.",
      ar: "خط تجميع: \"عزم ربط البرغي خاطئ\" رقمه 180 لأن الاكتشاف بصري فقط، فيُخطط لمفك بعزم مضبوط.",
    },
  },
  qfd: {
    what: {
      en: "Quality Function Deployment, the \"House of Quality\": a matrix that translates what customers ask for into measurable technical characteristics and shows which characteristics matter most.",
      ar: "نشر وظيفة الجودة أو \"بيت الجودة\": مصفوفة تترجم ما يطلبه العملاء إلى خصائص فنية قابلة للقياس، وتوضح أي الخصائص أهم.",
    },
    gives: {
      en: "The House of Quality matrix, a priority score for each technical characteristic, the top priority and its share, and requirements not covered by any characteristic.",
      ar: "مصفوفة بيت الجودة، ودرجة أولوية لكل خاصية فنية، والخاصية الأولى ونسبتها، والمتطلبات التي لا تغطيها أي خاصية.",
    },
    example: {
      en: "\"Easy to open\" and \"no leaks\" translated into torque, seal width and wall thickness: removal torque carries 38% of the priority.",
      ar: "\"سهل الفتح\" و\"لا يسرّب\" تُرجما إلى عزم الفتح وعرض الإحكام وسماكة الجدار، وعزم الفتح يحمل 38% من الأولوية.",
    },
  },
  "control-plan": {
    what: {
      en: "A table that says, for each process step, which characteristics are controlled, to what specification, with what method, how often, and what to do when something goes wrong. It is how improvements are held in place.",
      ar: "جدول يحدد لكل خطوة في العملية الخصائص المضبوطة، ومواصفتها، وطريقة قياسها، وتكرارها، وما يجب فعله عند حدوث خلل. هو ما يحافظ على التحسينات.",
    },
    gives: {
      en: "How complete the plan is, critical and significant characteristics, critical rows with gaps (no method, frequency or reaction plan), and completeness per process step.",
      ar: "مدى اكتمال الخطة، والخصائص الحرجة والمهمة، والصفوف الحرجة الناقصة (بلا طريقة أو تكرار أو خطة استجابة)، والاكتمال لكل خطوة في العملية.",
    },
    example: {
      en: "18 characteristics across 5 steps: 86% complete, but two critical dimensions have no reaction plan.",
      ar: "18 خاصية عبر 5 خطوات: الخطة مكتملة بنسبة 86%، لكن بُعدين حرجين بلا خطة استجابة.",
    },
  },
  triz: {
    what: {
      en: "The Theory of Inventive Problem Solving: when improving one thing makes another worse (stronger but heavier, faster but less accurate), TRIZ offers 40 inventive principles that others have used to remove such contradictions.",
      ar: "نظرية الحل الابتكاري للمشكلات: عندما يؤدي تحسين شيء إلى تدهور آخر (أقوى لكن أثقل، أسرع لكن أقل دقة)، تقدم تريز 40 مبدأً ابتكاريًا استخدمها آخرون لإزالة هذه التناقضات.",
    },
    gives: {
      en: "Step-by-step guidance to state the contradiction and look up the principles that apply. This tool has no calculation; record the ideas you generate in brainstorming or the prioritization matrix.",
      ar: "إرشادًا خطوة بخطوة لصياغة التناقض والبحث عن المبادئ المناسبة. لا تحتوي هذه الأداة على حسابات، وسجّل الأفكار التي تخرج بها في العصف الذهني أو مصفوفة الأولويات.",
    },
    example: {
      en: "A thinner bottle wall saves resin but collapses when stacked; the principle \"local quality\" leads to ribs only where the load acts.",
      ar: "جدار العبوة الأرق يوفر الحبيبات لكنه ينهار عند التكديس، ومبدأ \"الجودة الموضعية\" يقود إلى أضلاع تقوية في مواضع الحمل فقط.",
    },
  },
  "5s": {
    what: {
      en: "A workplace organisation method in five steps: Sort, Set in order, Shine, Standardise and Sustain. An audit scores each area on each step to show where the workplace slips.",
      ar: "طريقة لتنظيم مكان العمل في خمس خطوات: الفرز، والترتيب، والتنظيف، والتوحيد، والاستدامة. يقيّم التدقيق كل منطقة في كل خطوة ليظهر أين يتراجع مكان العمل.",
    },
    gives: {
      en: "The overall 5S score, scores per area and per pillar, the weakest pillar, and an area × pillar heat map.",
      ar: "درجة 5S الإجمالية، والدرجات لكل منطقة ولكل ركيزة، وأضعف ركيزة، وخريطة حرارية للمنطقة × الركيزة.",
    },
    example: {
      en: "Monthly audit of four areas: overall 68%, Sustain weakest everywhere — the team adds a weekly 10-minute check.",
      ar: "تدقيق شهري لأربع مناطق: الدرجة الإجمالية 68%، والاستدامة الأضعف في كل مكان، فيضيف الفريق فحصًا أسبوعيًا لمدة 10 دقائق.",
    },
  },
  vsm: {
    what: {
      en: "Value Stream Mapping: a map of all steps from raw material to customer, with cycle times, inventory and waiting between steps. It shows how little of the total lead time actually adds value.",
      ar: "رسم خريطة تدفق القيمة: خريطة لكل الخطوات من المادة الخام إلى العميل، مع أزمنة الدورة والمخزون والانتظار بين الخطوات. تُظهر كم يضيف القيمة فعلًا من إجمالي زمن التوريد، وغالبًا هو قليل جدًا.",
    },
    gives: {
      en: "Takt time, total lead time, value-added time and process cycle efficiency, the bottleneck step, a cycle time vs takt chart and a lead-time ladder.",
      ar: "زمن الإيقاع (Takt)، وإجمالي زمن التوريد، والزمن المضيف للقيمة، وكفاءة دورة العملية، وخطوة الاختناق، ومخطط زمن الدورة مقابل الإيقاع، وسلّم زمن التوريد.",
    },
    example: {
      en: "Five steps from moulding to shipping: 4.2 days of lead time, 6 minutes of value-added work. Welding exceeds takt and is the bottleneck.",
      ar: "خمس خطوات من القولبة إلى الشحن: زمن توريد 4.2 أيام مقابل 6 دقائق عمل مضيف للقيمة، واللحام يتجاوز زمن الإيقاع وهو الاختناق.",
    },
  },
  "poka-yoke": {
    what: {
      en: "Mistake-proofing: designing a part, fixture or process so the error cannot happen, or is caught immediately — a connector that fits only one way, a sensor that stops the line if a part is missing.",
      ar: "منع الخطأ: تصميم القطعة أو التثبيت أو العملية بحيث لا يمكن أن يقع الخطأ، أو يُكتشف فورًا، مثل موصل لا يدخل إلا باتجاه واحد، أو حساس يوقف الخط عند نقص قطعة.",
    },
    gives: {
      en: "Step-by-step guidance for finding where errors occur and choosing the strongest type of device (prevent before detect). This tool has no calculation; rank the candidates with the PFMEA or prioritization matrix.",
      ar: "إرشادًا خطوة بخطوة لتحديد مواضع وقوع الأخطاء واختيار أقوى نوع من الوسائل (المنع قبل الاكتشاف). لا تحتوي هذه الأداة على حسابات، ورتّب الوسائل المقترحة بتحليل PFMEA أو مصفوفة الأولويات.",
    },
    example: {
      en: "Labels sometimes applied upside down: a notch in the label and a matching pin in the fixture make it impossible.",
      ar: "تُلصق الملصقات أحيانًا مقلوبة: شق في الملصق ومسمار مقابل في أداة التثبيت يجعلان ذلك مستحيلًا.",
    },
  },
  "visual-management-kanban": {
    what: {
      en: "A pull system where cards (kanbans) signal when to make or order more of a part, so stock stays between a minimum and a maximum without forecasting. This tool sizes the number of cards.",
      ar: "نظام سحب تُشير فيه البطاقات (كانبان) إلى وقت تصنيع قطعة أو طلبها، فيبقى المخزون بين حد أدنى وحد أعلى دون توقعات. تحسب هذه الأداة عدد البطاقات.",
    },
    gives: {
      en: "The number of kanban cards per part, the maximum inventory each loop can hold, and parts where the container size or lead time drives stock up.",
      ar: "عدد بطاقات كانبان لكل قطعة، وأقصى مخزون يمكن أن تحمله كل دورة، والقطع التي يرفع فيها حجم الحاوية أو زمن التوريد المخزون.",
    },
    example: {
      en: "Caps used at 2,400 a day, 2-day lead time, 10% safety, boxes of 500: 11 cards, at most 5,500 caps in the loop.",
      ar: "أغطية يُستهلك منها 2400 يوميًا، وزمن توريد يومان، وأمان 10%، وصناديق من 500: إحدى عشرة بطاقة، وبحد أقصى 5500 غطاء في الدورة.",
    },
  },
  smed: {
    what: {
      en: "Single-Minute Exchange of Die: a method to cut changeover time by separating work that needs the machine stopped (internal) from work that can be done while it runs (external), then moving and shortening as much as possible.",
      ar: "تغيير القالب في دقائق (SMED): طريقة لتقليل زمن التغيير بفصل العمل الذي يتطلب إيقاف الآلة (داخلي) عن العمل الممكن أثناء تشغيلها (خارجي)، ثم نقل أكبر قدر منه واختصاره.",
    },
    gives: {
      en: "Current and proposed changeover time, the reduction, work already done while running, machine hours freed per year, and a before-and-after chart.",
      ar: "زمن التغيير الحالي والمقترح، ونسبة التقليل، والعمل المنجز أثناء التشغيل، وساعات الآلة المحررة سنويًا، ومخطط قبل وبعد.",
    },
    example: {
      en: "A 95-minute mould change: moving pre-heating and tool preparation outside cuts it to 38 minutes, freeing 190 machine hours a year.",
      ar: "تغيير قالب في 95 دقيقة: نقل التسخين المسبق وتجهيز العدد إلى خارج زمن التوقف يخفضه إلى 38 دقيقة، ويحرر 190 ساعة آلة سنويًا.",
    },
  },
  pdca: {
    what: {
      en: "The improvement cycle Plan–Do–Check–Act: plan a change, try it on a small scale, check the result against the goal, then adopt it or adjust and go round again.",
      ar: "دورة التحسين خطط–نفّذ–افحص–صحّح: خطط للتغيير، وجرّبه على نطاق صغير، وافحص النتيجة مقابل الهدف، ثم اعتمده أو عدّله وابدأ دورة جديدة.",
    },
    gives: {
      en: "Progress through the four phases, completion per phase, overdue actions, the current phase, and actions without an owner.",
      ar: "التقدم عبر المراحل الأربع، ونسبة الإنجاز لكل مرحلة، والإجراءات المتأخرة، والمرحلة الحالية، والإجراءات التي بلا مسؤول.",
    },
    example: {
      en: "Trial of a new packing layout on one line: Plan and Do complete, Check scheduled for Thursday, Act not started.",
      ar: "تجربة ترتيب تغليف جديد على خط واحد: التخطيط والتنفيذ منجزان، والفحص مجدول يوم الخميس، والتصحيح لم يبدأ.",
    },
  },
  sdca: {
    what: {
      en: "The standardisation cycle Standardise–Do–Check–Act: write the best-known way as a standard, train and work to it, check it is followed and still works, and correct it. It keeps gains from fading.",
      ar: "دورة التوحيد وحّد–نفّذ–افحص–صحّح: اكتب أفضل طريقة معروفة كمعيار، ودرّب واعمل وفقه، وافحص الالتزام به وفاعليته، ثم صحّحه. تحافظ على المكاسب من التلاشي.",
    },
    gives: {
      en: "Progress through the four phases, completion per phase, overdue actions, the current phase, and actions without an owner.",
      ar: "التقدم عبر المراحل الأربع، ونسبة الإنجاز لكل مرحلة، والإجراءات المتأخرة، والمرحلة الحالية، والإجراءات التي بلا مسؤول.",
    },
    example: {
      en: "New torque standard for a station: written and trained, the first audit found two operators skipping a check, so the visual aid is improved.",
      ar: "معيار عزم جديد لمحطة: كُتب ودُرّب عليه، ووجد التدقيق الأول مشغّلَين يتجاوزان فحصًا، فتُحسّن الوسيلة البصرية.",
    },
  },
  "kaizen-gemba": {
    what: {
      en: "Going to the actual workplace (the gemba) to observe the work, note waste — waiting, motion, transport, defects, over-processing, inventory, over-production — and make small improvements on the spot.",
      ar: "الذهاب إلى مكان العمل الفعلي (الجيمبا) لملاحظة العمل وتسجيل الهدر، كالانتظار والحركة والنقل والعيوب والمعالجة الزائدة والمخزون والإنتاج الزائد، وإجراء تحسينات صغيرة في الموقع.",
    },
    gives: {
      en: "Observations by type of waste, the most frequent waste, before-and-after results where you measured them, and the average improvement.",
      ar: "الملاحظات حسب نوع الهدر، والهدر الأكثر تكرارًا، ونتائج قبل وبعد حيث قستها، ومتوسط التحسين.",
    },
    example: {
      en: "A one-hour gemba walk logs 14 observations; motion is most frequent. Moving the label roll to the operator cuts reach time from 6 to 2 seconds.",
      ar: "جولة جيمبا لمدة ساعة تسجل 14 ملاحظة، والحركة هي الأكثر تكرارًا. نقل لفة الملصقات قرب المشغّل يخفض زمن الوصول من 6 ثوانٍ إلى ثانيتين.",
    },
  },
  "tpm-metrics": {
    what: {
      en: "Total Productive Maintenance metrics, led by OEE (overall equipment effectiveness): how much of the planned time a machine actually produces good parts at full speed, split into availability, performance and quality.",
      ar: "مؤشرات الصيانة الإنتاجية الشاملة، وأهمها الفعالية الكلية للمعدات (OEE): كم من الوقت المخطط تنتج فيه الآلة فعلًا قطعًا جيدة بالسرعة الكاملة، مقسمة إلى التوافر والأداء والجودة.",
    },
    gives: {
      en: "OEE with availability, performance and quality for each machine and overall, MTBF and MTTR when you enter failures and repair time, and which loss to attack first.",
      ar: "الفعالية الكلية مع التوافر والأداء والجودة لكل آلة وللمجموع، ومتوسط الزمن بين الأعطال ومتوسط زمن الإصلاح عند إدخال الأعطال وزمن الإصلاح، وأي خسارة تُعالج أولًا.",
    },
    example: {
      en: "Three presses over a week: OEE 61%; availability is the weakest factor because of 9 hours of breakdowns on press 2.",
      ar: "ثلاثة مكابس خلال أسبوع: الفعالية الكلية 61%، والتوافر هو الأضعف بسبب 9 ساعات أعطال في المكبس 2.",
    },
  },
  "spaghetti-diagram": {
    what: {
      en: "A drawing of the path a person or product travels through a workplace, traced like spaghetti on the floor plan. Tangled, long lines show wasted walking and transport.",
      ar: "رسم للمسار الذي يقطعه شخص أو منتج في مكان العمل، يُخطط كالمعكرونة على مخطط الأرضية. الخطوط المتشابكة والطويلة تكشف المشي والنقل المهدر.",
    },
    gives: {
      en: "The path drawn on your layout, distance per cycle and per day, walking time per day, returns to earlier locations, and the longest moves.",
      ar: "المسار مرسومًا على المخطط، والمسافة لكل دورة ولكل يوم، وزمن المشي اليومي، ومرات الرجوع إلى مواقع سابقة، وأطول التنقلات.",
    },
    example: {
      en: "A material handler visits 8 points per cycle: 4.6 km a day, with three returns to the scale. Moving the scale next to the racks saves 1.4 km.",
      ar: "عامل مناولة يزور 8 نقاط في كل دورة: 4.6 كم يوميًا مع ثلاث مرات رجوع إلى الميزان. نقل الميزان بجوار الرفوف يوفر 1.4 كم.",
    },
  },
};
