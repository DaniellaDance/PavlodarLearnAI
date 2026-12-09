(function () {
  "use strict";
  var language = document.getElementById("language");
  var task = document.getElementById("task");
  var answer = document.getElementById("answer");
  var result = document.getElementById("result");
  var copy = {
    ru: {subtitle:"Учимся самостоятельно — даже без интернета", title:"Разберём задание", task:"Условие или пример", answer:"Твой ответ", placeholder:"Например: 25 + 17", answerPlaceholder:"Введи ответ", button:"Проверить ответ", about:"Работает локально", aboutText:"Программа не отправляет задания в интернет. Первая версия умеет проверять простые арифметические примеры и давать учебные подсказки. Для сложных предметов возможности будут расширяться."},
    kk: {subtitle:"Интернетсіз де өз бетіңізше оқыңыз", title:"Тапсырманы бірге талдайық", task:"Тапсырма шарты немесе мысал", answer:"Сенің жауабың", placeholder:"Мысалы: 25 + 17", answerPlaceholder:"Жауабыңды енгіз", button:"Жауапты тексеру", about:"Жергілікті режимде жұмыс істейді", aboutText:"Бағдарлама тапсырмаларды интернетке жібермейді. Бірінші нұсқа қарапайым арифметикалық мысалдарды тексеріп, оқу кеңестерін береді. Басқа пәндердің мүмкіндіктері біртіндеп кеңейтіледі."}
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
  language.addEventListener("change", setLanguage);
  document.getElementById("check").addEventListener("click", function () {
    result.textContent = language.value === "kk" ? "Тексерілуде…" : "Проверяю…";
    fetch("/api/tutor", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({language:language.value, task:task.value, answer:answer.value})})
      .then(function (r) { return r.json(); })
      .then(function (data) {
        result.textContent = data.message + (data.hint ? "\n\n" + data.hint : "") + (data.check_question ? "\n\n" + data.check_question : "");
        result.className = "result " + data.status;
      })
      .catch(function () {
        result.textContent = language.value === "kk" ? "Жергілікті бағдарламаға қосылу мүмкін болмады. start_windows.bat файлын қайта іске қосыңыз." : "Не удалось связаться с локальной программой. Запустите start_windows.bat ещё раз.";
        result.className = "result error";
      });
  });
  setLanguage();
}());
