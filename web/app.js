(function () {
  "use strict";
  var language = document.getElementById("language");
  var task = document.getElementById("task");
  var answer = document.getElementById("answer");
  var result = document.getElementById("result");
  var copy = {
    ru: {subtitle:"Учимся самостоятельно — даже без интернета", title:"Разберём задание", task:"Условие или пример", answer:"Твой ответ", placeholder:"Например: 25 + 17", answerPlaceholder:"Введи ответ", button:"Проверить ответ", about:"Работает локально", aboutText:"Основная логика выполняется прямо на устройстве. После загрузки приложения интернет не нужен."},
    kk: {subtitle:"Интернетсіз де өз бетіңізше оқыңыз", title:"Тапсырманы бірге талдайық", task:"Тапсырма шарты немесе мысал", answer:"Сенің жауабың", placeholder:"Мысалы: 25 + 17", answerPlaceholder:"Жауабыңды енгіз", button:"Жауапты тексеру", about:"Жергілікті режимде жұмыс істейді", aboutText:"Негізгі логика тікелей құрылғыда орындалады. Қолданба жүктелгеннен кейін интернет қажет емес."}
  };
  function setLanguage() {
    var c = copy[language.value];
    document.getElementById("subtitle").textContent = c.subtitle;
    document.getElementById("taskTitle").textContent = c.title;
    document.getElementById("taskLabel").textContent = c.task;
    document.getElementById("answerLabel").textContent = c.answer;
    task.placeholder = c.placeholder;
    answer.placeholder = c.answerPlaceholder;
    document.getElementById("check").textContent = c.button;
    document.getElementById("aboutTitle").textContent = c.about;
    document.getElementById("aboutText").textContent = c.aboutText;
    result.textContent = "";
  }
  function showResponse(data) {
    result.textContent = data.message + (data.hint ? "\n\n" + data.hint : "") + (data.check_question ? "\n\n" + data.check_question : "");
    result.className = "result " + data.status;
  }
  language.addEventListener("change", setLanguage);
  document.getElementById("check").addEventListener("click", function () {
    try {
      showResponse(window.PavlodarTutor.tutor({language:language.value, task:task.value, answer:answer.value}));
    } catch (error) {
      result.textContent = language.value === "kk" ? "Қате орын алды. Бетті қайта жүктеңіз." : "Произошла ошибка. Перезагрузите страницу.";
      result.className = "result error";
    }
  });
  setLanguage();
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/service-worker.js").catch(function () {});
    });
  }
}());