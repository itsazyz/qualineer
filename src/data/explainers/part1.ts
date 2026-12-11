import type { Explainer } from "../explainers";

// Tools 1–18 of the catalog.
export const PART1: Record<string, Explainer> = {
  fishbone: {
    what: {
      en: "A diagram shaped like a fish skeleton. The problem sits at the head, and every possible cause hangs on one of six bones: people, machine, method, material, measurement and environment. It makes a team look in every direction before blaming the obvious suspect.",
      ar: "مخطط على شكل هيكل سمكة: المشكلة في الرأس، وكل سبب محتمل يُعلَّق على أحد ستة عظام هي الأفراد والآلة والطريقة والمواد والقياس والبيئة. يجبر الفريق على البحث في كل الاتجاهات قبل اتهام السبب الظاهر.",
    },
    gives: {
      en: "The drawn fishbone with your causes on their bones, a count of causes per bone, the bones nobody has looked at yet, and, if you voted, the causes the team considers most likely.",
      ar: "مخطط عظم السمكة مرسومًا بأسبابك على عظامها، وعدد الأسباب في كل عظمة، والعظام التي لم يُبحث فيها بعد، وإن صوّتم فالأسباب التي يراها الفريق الأرجح.",
    },
    example: {
      en: "Short shots on an injection line: the team lists 14 causes. Most land on Machine and Method, none on Material — so they check the resin moisture before changing the mould.",
      ar: "حقن ناقص في خط القولبة: يسرد الفريق 14 سببًا، معظمها على الآلة والطريقة ولا شيء على المواد، فيفحصون رطوبة الحبيبات قبل تعديل القالب.",
    },
  },
  pareto: {
    what: {
      en: "A bar chart sorted from the most frequent category to the least, with a line showing the running total in percent. It shows that a few categories usually cause most of the trouble (the 80/20 rule).",
      ar: "مخطط أعمدة مرتب من الفئة الأكثر تكرارًا إلى الأقل، مع خط يوضح المجموع التراكمي بالنسبة المئوية. يُظهر أن فئات قليلة تسبب عادةً معظم المشكلة (قاعدة 80/20).",
    },
    gives: {
      en: "The Pareto chart, the categories that make up the first 80% (the vital few), each category's share, and a sentence telling you where to focus first.",
      ar: "مخطط باريتو، والفئات التي تشكّل أول 80% (القلة الحيوية)، ونسبة كل فئة، وجملة توضح أين تبدأ التحسين.",
    },
    example: {
      en: "950 paint defects in a month across 10 types: scratches, dents and mislabels make up 80%. Fixing those three removes most rejects; the other seven can wait.",
      ar: "950 عيب طلاء في شهر موزعة على 10 أنواع: الخدوش والانبعاجات والملصقات الخاطئة تشكّل 80%. معالجة هذه الثلاثة تزيل معظم المرفوضات، والسبعة الباقية تنتظر.",
    },
  },
  checksheets: {
    what: {
      en: "A simple tally form filled in where the problem happens: every time a defect or event occurs, it is marked under its category and, if you like, its shift, day or location. It turns opinions into counted facts.",
      ar: "نموذج عدّ بسيط يُملأ في مكان حدوث المشكلة: كلما وقع عيب أو حدث يُسجَّل تحت فئته، ويمكن تحديد الوردية أو اليوم أو الموقع. يحوّل الآراء إلى حقائق معدودة.",
    },
    gives: {
      en: "Totals per category, a category-by-period grid that shows when problems cluster, the most frequent category, and charts ready to feed a Pareto analysis.",
      ar: "مجموع كل فئة، وجدول فئة مقابل فترة يكشف متى تتجمع المشكلات، والفئة الأكثر تكرارًا، ومخططات جاهزة لتحليل باريتو.",
    },
    example: {
      en: "Operators tally packaging defects per shift for two weeks. The grid shows torn bags cluster on the night shift — the next question is what changes at night.",
      ar: "يعدّ المشغّلون عيوب التغليف لكل وردية لمدة أسبوعين، فيظهر أن الأكياس الممزقة تتركز في الوردية الليلية، والسؤال التالي: ما الذي يتغير ليلًا؟",
    },
  },
  flowchart: {
    what: {
      en: "A picture of a process drawn as boxes and arrows, from the moment it starts to the moment it ends. Each box is one step; a yes/no question is a decision that splits the path in two. Drawing it shows how the work really flows — including the loops back, the waits and the hand-offs that nobody notices in a written procedure.",
      ar: "صورة للعملية مرسومة كمربعات وأسهم، من لحظة بدايتها إلى لحظة نهايتها. كل مربع خطوة واحدة، والسؤال الذي إجابته نعم أو لا قرار يقسم المسار إلى اثنين. رسمها يكشف كيف يسير العمل فعلًا، بما في ذلك الرجوع إلى الخلف والانتظار وانتقال العمل بين الأشخاص، وهي أمور لا تظهر في الإجراء المكتوب.",
    },
    gives: {
      en: "Your process drawn as a flowchart (with the yes and no branches), how many times work changes hands, the rework loops, steps that can never be reached, paths that stop without an end, the longest step if you entered times, and a table of all steps.",
      ar: "عمليتك مرسومة كمخطط انسيابي بفرعي نعم ولا، وعدد مرات انتقال العمل بين الأشخاص، وحلقات إعادة العمل، والخطوات التي لا يمكن الوصول إليها، والمسارات التي تتوقف دون نهاية، وأطول خطوة إن أدخلت الأزمنة، وجدولًا بكل الخطوات.",
    },
    example: {
      en: "Receiving inspection in 9 boxes: the chart shows two decisions, a loop back when documents are missing, and four hand-offs between Warehouse, Procurement and Quality. The loop takes 60 minutes each time — that becomes the improvement target.",
      ar: "فحص الاستلام في 9 مربعات: يُظهر المخطط قرارين، وحلقة رجوع عند نقص المستندات، وأربع مرات ينتقل فيها العمل بين المستودع والمشتريات والجودة. الحلقة تستغرق 60 دقيقة في كل مرة، فتصبح هدف التحسين.",
    },
  },
  "control-charts-variables": {
    what: {
      en: "A time-ordered chart of a measured value (a diameter, a weight, a temperature) with a centre line and two control limits calculated from the process itself. Points inside the limits are normal variation; points outside, or unusual patterns, mean something has changed.",
      ar: "مخطط مرتب زمنيًا لقيمة مقاسة (قطر، وزن، حرارة) مع خط مركزي وحدّي تحكم يُحسبان من العملية نفسها. النقاط داخل الحدود تباين طبيعي، والنقاط خارجها أو الأنماط غير المعتادة تعني أن شيئًا ما تغيّر.",
    },
    gives: {
      en: "The right chart for your data (individuals, X̄-R or X̄-S), the centre line and limits, every point flagged by the standard rules with the reason, and a verdict on whether the process is stable.",
      ar: "المخطط المناسب لبياناتك (قيم فردية أو X̄-R أو X̄-S)، والخط المركزي والحدود، وكل نقطة خالفت القواعد القياسية مع سبب ذلك، وحكمًا على استقرار العملية.",
    },
    example: {
      en: "Fill weights of 25 subgroups of 5 bottles: two points above the upper limit after a nozzle change on day 18. The process was stable before that, so the nozzle is the first suspect.",
      ar: "أوزان التعبئة لـ25 مجموعة من 5 عبوات: نقطتان فوق الحد الأعلى بعد تغيير فوهة في اليوم 18. كانت العملية مستقرة قبل ذلك، فالفوهة هي المشتبه الأول.",
    },
  },
  "control-charts-attributes": {
    what: {
      en: "A control chart for counts instead of measurements: defective parts per lot, defects per unit, errors per form. It tells you whether today's count is normal for this process or a real change.",
      ar: "مخطط تحكم للأعداد بدل القياسات: القطع المعيبة في كل دفعة، أو العيوب في كل وحدة، أو الأخطاء في كل نموذج. يخبرك هل عدد اليوم طبيعي لهذه العملية أم تغيّر حقيقي.",
    },
    gives: {
      en: "The right chart (p, np, c or u, chosen from your data), the average rate, control limits that adjust to sample size, the points that signal a change, and what they mean.",
      ar: "المخطط المناسب (p أو np أو c أو u حسب بياناتك)، والمعدل المتوسط، وحدود تحكم تتكيف مع حجم العينة، والنقاط التي تشير إلى تغيّر ومعناها.",
    },
    example: {
      en: "Defective caps per daily lot of 500 over 30 days: one day at 4.8% against a 1.9% average, above the limit. That day used a new resin batch.",
      ar: "الأغطية المعيبة في دفعة يومية من 500 لمدة 30 يومًا: يوم واحد بنسبة 4.8% مقابل متوسط 1.9%، فوق الحد. في ذلك اليوم استُخدمت دفعة حبيبات جديدة.",
    },
  },
  histogram: {
    what: {
      en: "A bar chart that shows how a set of measurements is spread: how many values fall in each range. It reveals the centre, the spread, whether the shape is symmetric, and whether parts fall outside the specification.",
      ar: "مخطط أعمدة يوضح كيف تتوزع مجموعة قياسات: كم قيمة تقع في كل نطاق. يكشف المركز والانتشار وتماثل الشكل، وهل توجد قطع خارج المواصفة.",
    },
    gives: {
      en: "The histogram with your specification limits drawn on it, the mean, median, spread, minimum and maximum, skewness, a normality test, and how many values are out of spec.",
      ar: "المدرج التكراري مع حدود المواصفة مرسومة عليه، والمتوسط والوسيط والانتشار وأصغر وأكبر قيمة، ومقدار الالتواء، واختبار التوزيع الطبيعي، وعدد القيم خارج المواصفة.",
    },
    example: {
      en: "120 shaft diameters: the bars are centred but two humps appear. The parts came from two machines with different settings — a box plot by machine confirms it.",
      ar: "120 قطرًا لعمود دوار: الأعمدة متمركزة لكن يظهر سنامان. القطع جاءت من آلتين بإعدادين مختلفين، ومخطط الصندوق حسب الآلة يؤكد ذلك.",
    },
  },
  scatter: {
    what: {
      en: "A chart of pairs of values, one on each axis, to see whether two things move together — for example oven temperature and coating thickness. A clear slope suggests a relationship; a cloud suggests none.",
      ar: "مخطط لأزواج من القيم، كل قيمة على محور، لمعرفة هل يتحرك شيئان معًا، مثل حرارة الفرن وسماكة الطلاء. الميل الواضح يشير إلى علاقة، والسحابة المبعثرة تشير إلى عدمها.",
    },
    gives: {
      en: "The scatter diagram with a trend line, the correlation and its strength in words, whether it is statistically significant, and a reminder that correlation alone does not prove cause.",
      ar: "مخطط الانتشار مع خط الاتجاه، ومعامل الارتباط وقوته بالكلمات، وهل هو ذو دلالة إحصائية، وتذكيرًا بأن الارتباط وحده لا يثبت السببية.",
    },
    example: {
      en: "30 batches of cure time against hardness: r = 0.82, strong and significant. Longer cure gives harder parts, worth confirming with a designed experiment.",
      ar: "30 دفعة: زمن المعالجة مقابل الصلادة، r = 0.82، علاقة قوية وذات دلالة. زمن المعالجة الأطول يعطي قطعًا أصلب، ويستحق التأكيد بتجربة مصممة.",
    },
  },
  "box-plot": {
    what: {
      en: "A compact picture of a set of values: a box for the middle half, a line for the median, whiskers for the normal range and dots for outliers. Placing several boxes side by side compares machines, shifts or suppliers at a glance.",
      ar: "صورة مختصرة لمجموعة قيم: صندوق للنصف الأوسط، وخط للوسيط، وشوارب للنطاق المعتاد، ونقاط للقيم الشاذة. وضع عدة صناديق جنبًا إلى جنب يقارن الآلات أو الورديات أو الموردين بنظرة واحدة.",
    },
    gives: {
      en: "Box plots per group, the median and quartiles of each group, the outliers with their values, and which group differs most.",
      ar: "مخطط صندوقي لكل مجموعة، والوسيط والربيعيات لكل منها، والقيم الشاذة بقيمها، والمجموعة الأكثر اختلافًا.",
    },
    example: {
      en: "Seal strength from three shifts: the night shift box sits lower with two low outliers. The next step is to check the sealing temperature log for nights.",
      ar: "قوة اللحام من ثلاث ورديات: صندوق الوردية الليلية أدنى مع قيمتين شاذتين منخفضتين. الخطوة التالية مراجعة سجل حرارة اللحام ليلًا.",
    },
  },
  "process-capability": {
    what: {
      en: "A check of whether a stable process can meet its specification. It compares the spread of your measurements with the width between the lower and upper limits and expresses it as indices such as Cp and Cpk (1.33 or more is usually required).",
      ar: "فحص لقدرة عملية مستقرة على تحقيق مواصفتها. يقارن انتشار قياساتك بالمسافة بين الحدين الأدنى والأعلى، ويعبر عن ذلك بمؤشرات مثل Cp وCpk (المطلوب عادةً 1.33 فأكثر).",
    },
    gives: {
      en: "Cp, Cpk, Pp and Ppk, the expected parts per million outside the limits, a histogram with the limits, and whether the problem is the spread or the centring.",
      ar: "مؤشرات Cp وCpk وPp وPpk، والعدد المتوقع من القطع في المليون خارج الحدود، ومدرجًا تكراريًا مع الحدود، وهل المشكلة في الانتشار أم في التمركز.",
    },
    example: {
      en: "Bore diameter 10.00 ± 0.05 mm, 100 parts: Cp 1.6 but Cpk 0.9. The spread is fine; the process runs off-centre, so a tool offset fixes it without new equipment.",
      ar: "قطر الثقب 10.00 ± 0.05 مم، 100 قطعة: Cp يساوي 1.6 لكن Cpk يساوي 0.9. الانتشار جيد لكن العملية منزاحة عن المركز، فتعديل إزاحة العدة يحل المشكلة دون معدات جديدة.",
    },
  },
  doe: {
    what: {
      en: "A planned set of trials where you change several factors at once in a structured way (for example temperature, pressure and time at two levels each) to learn which factors really drive the result and how they interact.",
      ar: "مجموعة تجارب مخططة تغيّر فيها عدة عوامل معًا بطريقة منظمة (مثل الحرارة والضغط والزمن بمستويين لكل منها) لتعرف أي العوامل تؤثر فعلًا في النتيجة وكيف تتفاعل.",
    },
    gives: {
      en: "The effect of each factor and each interaction, ranked in a Pareto of effects, main-effect plots, and the factor settings that give the best response.",
      ar: "أثر كل عامل وكل تفاعل مرتبًا في مخطط باريتو للآثار، ومخططات الآثار الرئيسية، وإعدادات العوامل التي تعطي أفضل نتيجة.",
    },
    example: {
      en: "8 runs of a 2×2×2 design on weld strength: pressure has the largest effect, time almost none. The team raises pressure and shortens the cycle.",
      ar: "8 تجارب بتصميم 2×2×2 على قوة اللحام: للضغط أكبر أثر وللزمن أثر شبه معدوم، فيرفع الفريق الضغط ويقصّر الدورة.",
    },
  },
  "hypothesis-testing": {
    what: {
      en: "A statistical test that answers a yes/no question with data: is the new average really different from the target, or is supplier A really better than supplier B — or could the difference be chance?",
      ar: "اختبار إحصائي يجيب عن سؤال نعم أو لا بالبيانات: هل المتوسط الجديد يختلف فعلًا عن الهدف؟ هل المورد أ أفضل فعلًا من المورد ب؟ أم أن الفرق مجرد صدفة؟",
    },
    gives: {
      en: "The right test for your data (one-sample or two-sample t-test with a non-parametric check), the p-value, the size of the difference, and a plain conclusion at your chosen significance level.",
      ar: "الاختبار المناسب لبياناتك (اختبار t لعينة واحدة أو عينتين مع فحص لا معلمي)، وقيمة p، وحجم الفرق، واستنتاجًا واضحًا عند مستوى الدلالة الذي تختاره.",
    },
    example: {
      en: "Tensile strength of 15 samples from each of two suppliers: p = 0.003. The difference of 12 MPa is real, not chance, so the purchasing decision can rely on it.",
      ar: "قوة الشد لـ15 عينة من كل مورد من موردين: p = 0.003. الفرق البالغ 12 ميغاباسكال حقيقي وليس صدفة، فيمكن الاعتماد عليه في قرار الشراء.",
    },
  },
  regression: {
    what: {
      en: "A method that fits a straight line through pairs of values so you can predict one from the other — for example scrap rate from line speed — and see how reliable that prediction is.",
      ar: "طريقة تمرر خطًا مستقيمًا عبر أزواج من القيم لتتنبأ بإحداها من الأخرى، مثل نسبة الهالك من سرعة الخط، وتعرف مدى موثوقية هذا التنبؤ.",
    },
    gives: {
      en: "The fitted equation, R² (how much the line explains), whether the slope is significant, a residual plot to check the fit, and a prediction with its interval for any value you enter.",
      ar: "معادلة الخط، وR² (كم يفسر الخط من التباين)، وهل الميل ذو دلالة، ومخطط البواقي للتحقق من الملاءمة، وتنبؤًا مع مداه لأي قيمة تُدخلها.",
    },
    example: {
      en: "Line speed vs scrap for 40 shifts: each extra 10 m/min adds 0.6% scrap (R² 0.71). At the planned 120 m/min the model predicts 4.1% to 5.3% scrap.",
      ar: "سرعة الخط مقابل الهالك لـ40 وردية: كل 10 م/د إضافية تضيف 0.6% هالكًا (R² = 0.71). عند السرعة المخططة 120 م/د يتنبأ النموذج بهالك بين 4.1% و5.3%.",
    },
  },
  anova: {
    what: {
      en: "A test that compares the averages of three or more groups at once — machines, operators, suppliers — and tells you whether at least one really differs, instead of running many pairwise tests.",
      ar: "اختبار يقارن متوسطات ثلاث مجموعات أو أكثر دفعة واحدة، كالآلات أو المشغّلين أو الموردين، ويخبرك هل تختلف إحداها على الأقل فعلًا، بدل إجراء اختبارات ثنائية كثيرة.",
    },
    gives: {
      en: "The F test and p-value, the share of variation explained by the groups, a check that group spreads are similar, a chart of values by group, and which groups stand apart.",
      ar: "اختبار F وقيمة p، ونسبة التباين التي تفسرها المجموعات، وفحصًا لتشابه انتشار المجموعات، ومخططًا للقيم حسب المجموعة، والمجموعات المختلفة عن غيرها.",
    },
    example: {
      en: "Cycle times from four operators: p = 0.01, and operator D averages 9 seconds longer. Observing D's method shows an extra handling step.",
      ar: "أزمنة الدورة لأربعة مشغّلين: p = 0.01، ومتوسط المشغّل د أطول بـ9 ثوانٍ. ملاحظة طريقة د تكشف خطوة مناولة زائدة.",
    },
  },
  "run-chart": {
    what: {
      en: "A simple line chart of a measure over time with its median drawn across. Without any statistics it shows trends, shifts and cycles — a quick first look before a control chart.",
      ar: "مخطط خطي بسيط لمقياس عبر الزمن مع رسم الوسيط بعرضه. يكشف دون إحصاء معقد الاتجاهات والانزياحات والدورات، وهو نظرة أولى سريعة قبل مخطط التحكم.",
    },
    gives: {
      en: "The run chart with its median, the number of runs compared with what chance would give, any shift (6+ points on one side) or trend (5+ rising or falling), and what they suggest.",
      ar: "مخطط التشغيل مع الوسيط، وعدد التتابعات مقارنة بما تعطيه الصدفة، وأي انزياح (6 نقاط فأكثر في جهة واحدة) أو اتجاه (5 نقاط فأكثر صاعدة أو هابطة) وما يدل عليه.",
    },
    example: {
      en: "Weekly customer complaints for 20 weeks: 7 weeks in a row above the median after a packaging change. A real shift, not noise.",
      ar: "شكاوى العملاء الأسبوعية لـ20 أسبوعًا: 7 أسابيع متتالية فوق الوسيط بعد تغيير التغليف، وهذا انزياح حقيقي وليس ضوضاء.",
    },
  },
  "acceptance-sampling": {
    what: {
      en: "A rule for deciding whether to accept a whole lot by inspecting only a sample: check n parts, accept if c or fewer are defective. The tool shows how well a plan protects you and your supplier.",
      ar: "قاعدة لتقرير قبول دفعة كاملة بفحص عينة منها فقط: افحص n قطعة واقبل الدفعة إذا كان المعيب c أو أقل. تُظهر الأداة مدى حماية الخطة لك ولمورّدك.",
    },
    gives: {
      en: "The operating characteristic (OC) curve, the chance of accepting a good lot and of accepting a bad one, the worst average outgoing quality (AOQL), and whether the plan meets your AQL and LTPD.",
      ar: "منحنى خصائص التشغيل (OC)، واحتمال قبول دفعة جيدة واحتمال قبول دفعة سيئة، وأسوأ متوسط جودة خارجة (AOQL)، وهل تحقق الخطة مستويي AQL وLTPD.",
    },
    example: {
      en: "Lots of 2,000, sample 80, accept on 2 or fewer: a lot with 5% defects is still accepted 23% of the time — too risky, so the sample is increased.",
      ar: "دفعات من 2000 قطعة، عينة 80، القبول عند معيبين أو أقل: دفعة فيها 5% عيوب تُقبل مع ذلك في 23% من الحالات، وهذا خطر كبير، فتُزاد العينة.",
    },
  },
  affinity: {
    what: {
      en: "A way to sort a pile of ideas, complaints or observations into natural groups by meaning, then name each group. It turns 60 sticky notes into 6 themes you can act on.",
      ar: "طريقة لفرز كومة من الأفكار أو الشكاوى أو الملاحظات في مجموعات طبيعية حسب المعنى، ثم تسمية كل مجموعة. تحوّل 60 ورقة لاصقة إلى 6 محاور يمكن العمل عليها.",
    },
    gives: {
      en: "Your items organised under their themes, the size and total votes of each theme, the largest theme, and themes with a single item that may need merging.",
      ar: "عناصرك منظمة تحت محاورها، وحجم كل محور ومجموع أصواته، وأكبر محور، والمحاور ذات العنصر الواحد التي قد تحتاج إلى دمج.",
    },
    example: {
      en: "42 comments from an employee survey: grouped into Training, Equipment, Instructions and Logistics. Training holds the most items and votes.",
      ar: "42 تعليقًا من استبيان للموظفين جُمّعت في التدريب والمعدات والتعليمات والإمداد، والتدريب يضم أكثر العناصر والأصوات.",
    },
  },
  interrelationship: {
    what: {
      en: "A diagram of arrows between factors showing what causes what. The factor with the most arrows going out is a driver — fix it and several others improve; the one with most arrows coming in is an outcome to measure.",
      ar: "مخطط أسهم بين العوامل يوضح ما الذي يسبب ماذا. العامل الذي تخرج منه أكثر الأسهم محرك، وإصلاحه يحسن عوامل أخرى، والذي تدخل إليه أكثر الأسهم نتيجة تُقاس.",
    },
    gives: {
      en: "The drawn network of causes and effects, arrows out and in for every factor, the key driver and key outcome, and any two-way links that need a decision.",
      ar: "شبكة الأسباب والآثار مرسومة، وعدد الأسهم الخارجة والداخلة لكل عامل، والمحرك الرئيسي والنتيجة الرئيسية، وأي روابط في الاتجاهين تحتاج إلى حسم.",
    },
    example: {
      en: "Eight factors behind late deliveries: \"unclear work standards\" has four arrows out. It becomes the first project, ahead of buying equipment.",
      ar: "ثمانية عوامل وراء تأخر التسليم: \"معايير العمل غير الواضحة\" تخرج منها أربعة أسهم، فتصبح المشروع الأول قبل شراء المعدات.",
    },
  },
};
