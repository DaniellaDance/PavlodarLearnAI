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
  var interval = null, startedAt = 0, completed = {};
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
  function postJSON(url, payload) {
    if (typeof window.fetch === "function") {
      return window.fetch(url, {method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify(payload)}).then(function(response) {
          return response.json().then(function(data) {
            if (!response.ok) throw new Error(data.detail || "Ошибка запроса");
            return data;
          });
        });
    }
    return new Promise(function(resolve,reject) {
      var xhr = new XMLHttpRequest();
      xhr.open("POST",url,true); xhr.setRequestHeader("Content-Type","application/json");
      xhr.onload = function() {
        var data;
        try { data=JSON.parse(xhr.responseText || "{}"); }
        catch (_) { reject(new Error("Некорректный ответ сервера")); return; }
        if (xhr.status < 200 || xhr.status >= 300) reject(new Error(data.detail || "Ошибка запроса"));
        else resolve(data);
      };
      xhr.onerror=function(){reject(new Error("Нет соединения с локальным сервером"));};
      xhr.send(JSON.stringify(payload));
    });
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
    render();
    if (completed[picker.value]) { result.textContent = labels[language.value].saved; }
    else { result.textContent = ""; startTimer(); }
  }
  function changeMode() { stopTimer(); stats = load(); completed = stats.completed || {}; render(); syncTask(); }
  mode.addEventListener("change", changeMode);
  subject.addEventListener("change", function () { stopTimer(); stats = load(); completed = stats.completed || {}; render(); });
  language.addEventListener("change", function () { stopTimer(); stats = load(); completed = stats.completed || {}; render(); });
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
    var payload = {task_id:Number(picker.value),subject:subject.value,language:language.value,
      student_answer:answer.value,learning_mode:mode.value};
    var requestContext = {
      task_id: picker.value, subject: subject.value, language: language.value, mode: mode.value
    };
    function isSameSession() {
      return picker.value === requestContext.task_id &&
        subject.value === requestContext.subject &&
        language.value === requestContext.language &&
        mode.value === requestContext.mode;
    }
    postJSON("/api/tutor",payload)
      .then(function(data){
        return postJSON("/api/check",payload).then(function(check){return {guidance:data,correct:check.is_correct};});
      })
      .then(function(response){
        if (!isSameSession() || completed[requestContext.task_id]) { return; }
        var data=response.guidance, correct=response.correct===true;
        result.classList.add("response");
        result.textContent=[data.diagnosis].concat(data.hint_steps||[],[data.check_question]).filter(Boolean).join("\n\n");
        if(correct){
          result.textContent=(language.value==="kk"?"Дұрыс!\n\n":"Верно!\n\n")+result.textContent;
          stats.attempted++; stats.correct++; completed[picker.value]="correct";
          save(); render(); stopTimer();
        } else {
          stats.errors++; save(); render();
          if(mode.value==="lecture") {
            result.textContent += language.value==="kk"?"\n\nҚатені түзетіп, қайта жауап бер.":"\n\nИсправь ошибку и попробуй ещё раз.";
          }
          // In Blitz the countdown continues; in Lecture the learner may retry without a timer.
        }
      })
      .catch(function(e){result.textContent=e.message || "Не удалось связаться с ARMAN.";})
      .finally(function(){button.disabled=false;});
  }, true);
  stats = load(); completed = stats.completed || {}; render(); syncTask();
}());