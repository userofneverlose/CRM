document.addEventListener("DOMContentLoaded", () => {
    // 1. Быстрое заполнение демо-аккаунта на странице входа
    document.querySelectorAll("[data-demo-user]").forEach((el) => {
        el.addEventListener("click", () => {
            const userInput = document.getElementById("usernameInput");
            const passInput = document.getElementById("passwordInput");
            if (userInput && passInput) {
                userInput.value = el.dataset.demoUser;
                passInput.value = el.dataset.demoPass;
            }
        });
    });

    // 2. Автоматическая отправка формы при смене выпадающего списка
    document.querySelectorAll("select[data-auto-submit]").forEach((select) => {
        select.addEventListener("change", () => {
            select.form.submit();
        });
    });

    // 3. Подтверждение удаления через data-confirm
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });
});
