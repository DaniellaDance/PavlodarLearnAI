(function(root) {
  "use strict";
  var TEXT = {
    ru: {
      empty:"Напишите условие задания и свой ответ.",
      need:"Добавьте свой ответ — тогда я смогу его проверить.",
      correct:"Верно! Отличная работа.",
      wrong:"Пока ответ не совпадает с ожидаемым результатом. Давайте разберём решение по шагам.",
      hint:"Подсказка: сначала определите действие. Затем проверьте вычисление обратным действием.",
      check:"Проверочный вопрос: какое действие поможет проверить результат?",
      unknown:"Я пока не могу надёжно решить это задание автоматически. Разбейте его на шаги или выберите арифметический пример.",
      step:"Шаг: прочитайте условие, выделите известные данные и определите, что требуется найти."
    },
    kk: {
      empty:"Тапсырманың шартын және жауабыңызды жазыңыз.",
      need:"Жауапты тексеру үшін өз жауабыңызды енгізіңіз.",
      correct:"Дұрыс! Жарайсыз.",
      wrong:"Әзірге жауап күтілетін нәтижемен сәйкес келмейді. Шешімді қадамдап қарастырайық.",
      hint:"Кеңес: алдымен амалды анықтаңыз. Содан кейін нәтижені кері амалмен тексеріңіз.",
      check:"Тексеру сұрағы: нәтижені қандай амалмен тексеруге болады?",
      unknown:"Бұл тапсырманы әзірге автоматты түрде сенімді шеше алмаймын. Оны қадамдарға бөліңіз немесе арифметикалық мысал енгізіңіз.",
      step:"Қадам: шартты оқып, белгілі деректерді және нені табу керегін анықтаңыз."
    }
  };
  function parseArithmetic(input) {
    var source = String(input || "").trim().replace(/,/g, ".").replace(/×/g, "*").replace(/÷/g, "/").replace(/−/g, "-");
    var match = /(^|[^A-Za-z0-9_.])(-?[0-9]+(?:\.[0-9]+)?)\s*([+*/-])\s*(-?[0-9]+(?:\.[0-9]+)?)(?![A-Za-z0-9_.])/.exec(source);
    if (!match) return null;
    var a = Number(match[2]), b = Number(match[4]), value;
    if (!isFinite(a) || !isFinite(b)) return null;
    if (match[3] === "+") value = a + b;
    else if (match[3] === "-") value = a - b;
    else if (match[3] === "*") value = a * b;
    else if (match[3] === "/" && b !== 0) value = a / b;
    else return null;
    return isFinite(value) ? value : null;
  }
  function normalize(value) {
    return String(value).trim().replace(/,/g, ".").replace(/[ \t\r\n]/g, "");
  }
  function tutor(payload) {
    payload = payload || {};
    var t = TEXT[payload.language === "kk" ? "kk" : "ru"];
    var task = String(payload.task || "").slice(0, 2000).trim();
    var answer = String(payload.answer || "").slice(0, 200).trim();
    if (!task) return {status:"empty", message:t.empty, hint:"", check_question:""};
    if (!answer) return {status:"need_answer", message:t.need, hint:t.hint, check_question:t.check};
    var expected = parseArithmetic(task);
    if (expected === null) return {status:"unsupported", message:t.unknown, hint:t.step, check_question:t.check};
    if (normalize(answer) === normalize(expected)) return {status:"correct", message:t.correct, hint:t.check, check_question:""};
    return {status:"incorrect", message:t.wrong, hint:t.hint, check_question:t.check};
  }
  root.PavlodarTutor = {parseArithmetic:parseArithmetic, tutor:tutor};
}(typeof window !== "undefined" ? window : this));