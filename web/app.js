(function () {
  "use strict";
  var language = document.getElementById("language");
  var subject = document.getElementById("subject");
  var taskPicker = document.getElementById("taskPicker");
  var task = document.getElementById("task");
  var answer = document.getElementById("answer");
  var result = document.getElementById("result");
  var currentTaskId = null;

  var copy = {
    ru: {
      subtitle:"Учимся самостоятельно — даже без интернета",
      title:"Разберём задание", subject:"Предмет", chooseSubject:"Выбери предмет",
      chooseTask:"Выбери задание", task:"Условие задания", answer:"Твой ответ",
      answerPlaceholder:"Введи ответ", button:"Проверить ответ",
      loading:"Загружаю задания…", checking:"Разбираю ответ…",
      noTasks:"Для выбранного предмета и языка пока нет заданий.",
      selectTask:"Сначала выбери задание из списка.",
      about:"Работает локально",
      aboutText:"Выбери подготовленное задание и введи свой ответ. Репетитор объяснит ошибку и даст подсказки, не раскрывая правильный ответ."
    },
    kk: {
      subtitle:"Интернетсіз де өз бетіңізше оқыңыз",
      title:"Тапсырманы бірге талдайық", subject:"Пән", chooseSubject:"Пәнді таңда",
      chooseTask:"Тапсырманы таңда", task:"Тапсырма шарты", answer:"Сенің жауабың",
      answerPlaceholder:"Жауабыңды енгіз", button:"Жауапты тексеру",
      loading:"Тапсырмалар жүктелуде…", checking:"Жауап талдануда…",
      noTasks:"Таңдалған пән мен тілде әзірге тапсырмалар жоқ.",
      selectTask:"Алдымен тізімнен тапсырманы таңда.",
      about:"Жергілікті режимде жұмыс істейді",
      aboutText:"Дайын тапсырманы таңдап, жауабыңды енгіз. Репетитор қатені түсіндіріп, дұрыс жауапты ашпай кеңес береді."
    }
  };

  function showError(message) {
    result.textContent = message;
    result.className = "result error";
  }

  // Native Fetch where available; XMLHttpRequest fallback for older browsers.
  function requestJSON(url, options) {
    options = options || {};
    if (typeof window.fetch === "function") {
      return window.fetch(url, options).then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok, data: data };
        });
      });
    }
    return new Promise(function (resolve, reject) {
      var xhr = new XMLHttpRequest();
      xhr.open(options.method || "GET", url, true);
      if (options.headers) {
        Object.keys(options.headers).forEach(function (key) {
          xhr.setRequestHeader(key, options.headers[key]);
        });
      }
      xhr.onload = function () {
        var data;
        try { data = JSON.parse(xhr.responseText || "{}"); }
        catch (error) { reject(new Error("Invalid server response")); return; }
        resolve({ ok: xhr.status >= 200 && xhr.status < 300, data: data });
      };
      xhr.onerror = function () { reject(new Error("Network request failed")); };
      xhr.ontimeout = function () { reject(new Error("Request timed out")); };
      xhr.timeout = 30000;
      xhr.send(options.body || null);
    });
  }

  function setLanguageText() {
    var c = copy[language.value];
    document.getElementById("subtitle").textContent = c.subtitle;
    document.getElementById("taskTitle").textContent = c.title;
    document.getElementById("subjectLabel").textContent = c.subject;
    document.getElementById("taskPickerLabel").textContent = c.chooseTask;
    document.getElementById("taskLabel").textContent = c.task;
    document.getElementById("answerLabel").textContent = c.answer;
    answer.placeholder = c.answerPlaceholder;
    document.getElementById("check").textContent = c.button;
    document.getElementById("aboutTitle").textContent = c.about;
    document.getElementById("aboutText").textContent = c.aboutText;
    result.textContent = "";
  }

  function loadTasks() {
    var c = copy[language.value];
    currentTaskId = null;
    task.value = "";
    taskPicker.innerHTML = "";
    var first = document.createElement("option");
    first.value = "";
    first.textContent = c.loading;
    taskPicker.appendChild(first);
    result.textContent = "";
    requestJSON("/api/tasks?subject=" + encodeURIComponent(subject.value) +
      "&language=" + encodeURIComponent(language.value))
      .then(function (response) {
        if (!response.ok) { throw new Error("tasks"); }
        return response.data;
      })
      .then(function (items) {
        taskPicker.innerHTML = "";
        var placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = c.chooseTask;
        taskPicker.appendChild(placeholder);
        items.forEach(function (item) {
          var option = document.createElement("option");
          option.value = String(item.id);
          option.textContent = item.topic + " · " + item.level;
          option.dataset.task = item.task;
          taskPicker.appendChild(option);
        });
        if (!items.length) { showError(c.noTasks); }
      })
      .catch(function () { showError(language.value === "kk" ?
        "Тапсырмаларды жүктеу мүмкін болмады. Серверді қайта іске қосыңыз." :
        "Не удалось загрузить задания. Перезапустите локальный сервер."); });
  }

  language.addEventListener("change", function () {
    setLanguageText();
    loadTasks();
  });
  subject.addEventListener("change", loadTasks);
  taskPicker.addEventListener("change", function () {
    var option = taskPicker.options[taskPicker.selectedIndex];
    currentTaskId = taskPicker.value ? Number(taskPicker.value) : null;
    task.value = option && option.dataset.task ? option.dataset.task : "";
    result.textContent = "";
  });

  function showResponse(data) {
    var lines = [data.diagnosis].concat(data.hint_steps || []);
    if (data.check_question) { lines.push(data.check_question); }
    result.textContent = lines.filter(Boolean).join("\n\n");
    result.className = "result response";
  }

  document.getElementById("check").addEventListener("click", function () {
    if (!currentTaskId) { showError(copy[language.value].selectTask); return; }
    if (!answer.value.trim()) {
      showError(language.value === "kk" ? "Жауабыңды енгіз." : "Введи свой ответ.");
      return;
    }
    result.textContent = copy[language.value].checking;
    result.className = "result";
    requestJSON("/api/tutor", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        task_id:currentTaskId,
        subject:subject.value,
        language:language.value,
        student_answer:answer.value
      })
    }).then(function (response) {
      if (!response.ok) { throw new Error(response.data.detail || "Request failed"); }
      return response.data;
    }).then(showResponse).catch(function (error) {
      showError(error.message || (language.value === "kk" ?
        "Жергілікті репетиторға қосылу мүмкін болмады." :
        "Не удалось связаться с локальным репетитором."));
    });
  });


  // Choose a rendering profile without relying on user-agent sniffing.
  var displayMode = document.getElementById("displayMode");
  function prefersLightRendering() {
    var memory = Number(navigator.deviceMemory || 0);
    var cores = Number(navigator.hardwareConcurrency || 0);
    var connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    var saveData = Boolean(connection && connection.saveData);
    var reducedMotion = window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    return saveData || reducedMotion || (memory > 0 && memory <= 4) ||
      (cores > 0 && cores <= 4);
  }

  function applyDisplayMode() {
    if (!displayMode) { return; }
    var selected = displayMode.value;
    var lightweight = selected === "light" ||
      (selected === "auto" && prefersLightRendering());
    document.documentElement.setAttribute("data-render-mode",
      lightweight ? "light" : "full");
  }

  if (displayMode) {
    displayMode.addEventListener("change", applyDisplayMode);
    applyDisplayMode();
  }

  setLanguageText();
  loadTasks();
}());
