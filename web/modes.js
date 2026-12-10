(function () {
  "use strict";
  var mode = document.getElementById("learningMode");
  var description = document.getElementById("modeDescription");
  var counter = document.getElementById("modeCounter");
  var timerLabel = document.getElementById("modeTimer");
  var scoreLabel = document.getElementById("modeScore");
  var subject = document.getElementById("subject");
  var language = document.getElementById("language");
  var picker = document.getElementById("taskPicker");
  var answer = document.getElementById("answer");
  var result = document.getElementById("result");
  var button = document.getElementById("check");
  var seconds = 60, interval = null, startedAt = 0, completed = {};
  var stats = { correct: 0, errors: 0, attempted: 0 };
  var key = "pavlodar-learn-ai-progress-v1";
  var labels = {
    ru: { blitz:"Блиц: 60 секунд на задание. Можно запросить подсказки ARMAN; правильный ответ он не раскрывает.",
      lecture:"Лекция: изучай тему последовательно, отвечай на контрольные вопросы и закрепляй материал. Без ограничения времени.",
      correct:"Верно", wrong:"Есть ошибка. Используй наводящие вопросы ARMAN и попробуй ещё раз.",
      expired:"Время вышло. Задание отмечено как ошибка; перейди к следующему.",
      next:"Следующее задание", saved:"Прогресс сохранён на этом устройстве." },
    kk: { blitz:"Блиц: әр тапсырмаға 60 секунд. ARMAN кеңестерін сұрауға болады; дұрыс жауапты ашпайды.",
      lecture:"Дәріс: тақырыпты кезең-кезеңімен меңгеріп, бақылау сұрақтарына жауап бер. Уақыт шектелмейді.",
      correct:"Дұрыс", wrong:"Қате бар. ARMAN-ның бағыттаушы сұрақтарын пайдаланып, қайта көр.",
      expired:"Уақыт аяқталды. Тапсырма қате ретінде белгіленді; келесі тапсырмаға өт.",
      next:"Келесі тапсырма", saved:"Прогресс осы құрылғыда сақталды." }
  };
  function load() {
    try { var all = JSON.parse(localStorage.getItem(key) || "{}");
      return all[mode.value + ":" + subject.value + ":" + language.value] || {correct:0,errors:0,attempted:0,completed:{}};
    } catch (_) { return {correct:0,errors:0,attempted:0,completed:{}}; }
  }
  function save() {
    try {
      var all = JSON.parse(localStorage.getItem(key) || "{}");
      all[mode.value + ":" + subject.value + ":" + language.value] =
        {correct:stats.correct,errors:stats.errors,attempted:stats.attempted,completed:completed};
      localStorage.setItem(key, JSON.stringify(all));
    } catch (_) { /* Storage may be disabled; learning remains available. */ }
  }
  function render() {
    var total = Math.min(100, Math.max(1, picker.options.length - 1));
    counter.textContent = (language.value === "kk" ? "Тапсырма " : "Задание ") +
      Math.min(stats.attempted + 1, total) + (language.value === "kk" ? " / " : " из ") + total;
    scoreLabel.textContent = (language.value === "kk" ? "Дұрыс: " : "Верно: ") +
      stats.correct + (language.value === "kk" ? " · Қате: " : " · Ошибки: ") + stats.errors;
    timerLabel.hidden = mode.value !== "blitz";
    description.textContent = labels[language.value][mode.value];
  }
  function stopTimer() { if (interval) window.clearInterval(interval); interval = null; }
  function startTimer() {
    stopTimer(); if (mode.value !== "blitz") { timerLabel.textContent = "—"; return; }
    seconds = 60; startedAt = Date.now(); tick();
    interval = window.setInterval(tick, 250);
  }
  function tick() {
    var left = Math.max(0, 60 - Math.floor((Date.now() - startedAt) / 1000));
    timerLabel.textContent = String(Math.floor(left/60)).padStart(2,"0") + ":" + String(left%60).padStart(2,"0");
    if (left === 0) {
      stopTimer();
      if (picker.value && !completed[picker.value]) {
        completed[picker.value] = "timeout"; stats.errors++; stats.attempted++; save(); render();
        result.textContent = labels[language.value].expired;
      }
    }
  }
  function syncTask() {
    var option = picker.options[picker.selectedIndex];
    if (!option || !picker.value) { stopTimer(); return; }
    if (completed[picker.value]) { result.textContent = labels[language.value].saved; }
    else { result.textContent = ""; startTimer(); }
  }
  function changeMode() { stopTimer(); stats = load(); completed = stats.completed || {}; render(); syncTask(); }
  mode.addEventListener("change", changeMode);
  subject.addEventListener("change", function () { stats = load(); completed = stats.completed || {}; render(); });
  language.addEventListener("change", function () { render(); });
  picker.addEventListener("change", syncTask);
  document.addEventListener("click", function (event) {
    if (event.target !== button) return;
    event.stopImmediatePropagation();
    event.preventDefault();
    if (!picker.value || !answer.value.trim()) {
      result.textContent = language.value === "kk" ? "Тапсырманы және жауабыңды таңда." : "Выбери задание и введи ответ.";
      return;
    }
    var selected = picker.options[picker.selectedIndex];
    if (completed[picker.value]) {
      result.textContent = labels[language.value].saved; return;
    }
    button.disabled = true;
    result.textContent = language.value === "kk" ? "ARMAN жауапты талдауда…" : "ARMAN анализирует ответ…";
    fetch("/api/tutor", {method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({task_id:Number(picker.value),subject:subject.value,language:language.value,
        student_answer:answer.value,learning_mode:mode.value})})
      .then(function(r){return r.json().then(function(data){if(!r.ok) throw new Error(data.detail || "API error");return data;});})
      .then(function(data){
        return fetch("/api/check", {method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({task_id:Number(picker.value),subject:subject.value,
            language:language.value,student_answer:answer.value})})
          .then(function(r){if(!r.ok) throw new Error("Не удалось проверить результат");return r.json();})
          .then(function(check){return {guidance:data,correct:check.is_correct};});
      })
      .then(function(payload){
        var data = payload.guidance, correct = payload.correct === true;
        result.textContent = [data.diagnosis].concat(data.hint_steps || [], [data.check_question]).filter(Boolean).join("\n\n");
        if (correct) result.textContent = (language.value === "kk" ? "Дұрыс!\n\n" : "Верно!\n\n") + result.textContent;
        if (mode.value === "blitz" || correct) {
          stats.attempted++;
          if (correct) stats.correct++; else stats.errors++;
          completed[picker.value] = correct ? "correct" : "review";
          save(); render(); stopTimer();
        }
      })
      .catch(function(e){result.textContent=e.message || "Не удалось связаться с ARMAN.";})
      .finally(function(){button.disabled=false;});
  }, true);
  stats = load(); completed = stats.completed || {}; render(); syncTask();
}());