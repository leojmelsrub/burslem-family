(() => {
  const form = document.querySelector('.submit-form');
  const button = form.querySelector('button[type=submit]');
  const error = form.querySelector('.form-error');
  const response = form.elements.namedItem('g-recaptcha-response');
  const key = new URL(document.querySelector('script[src*="/recaptcha/api.js"]').src).searchParams.get('render');

  function resetButton() {
    button.disabled = false;
    button.textContent = 'Send submission';
    response.value = '';
  }

  window.addEventListener('pageshow', resetButton);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    error.hidden = true;
    button.disabled = true;
    button.textContent = 'Verifying...';
    response.value = '';
    let timer;
    try {
      const token = await new Promise((resolve, reject) => {
        timer = setTimeout(reject, 15000);
        window.grecaptcha.ready(async () => {
          try {
            resolve(await window.grecaptcha.execute(key, { action: 'submit' }));
          } catch (failure) {
            reject(failure);
          }
        });
      });
      if (!token || !form.reportValidity()) throw new Error('Submission incomplete');
      response.value = token;
      form.submit();
    } catch {
      error.hidden = false;
      resetButton();
    } finally {
      clearTimeout(timer);
    }
  });
})();
