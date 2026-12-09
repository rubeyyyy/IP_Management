(() => {
  const pageModule = document.currentScript.dataset.page;
  const content = document.querySelector('main');
  const notice = document.getElementById('connection-status');
  const message = notice.querySelector('[data-connection-message]');
  const serverLink = notice.querySelector('a');

  if (location.protocol === 'file:') {
    const page = location.pathname.split('/').pop();
    serverLink.href = new URL(page, serverLink.href).href;
    serverLink.hidden = false;
    message.textContent = 'Start the server with python backend/app.py, then open this page through the server.';
    notice.hidden = false;
    return;
  }

  import('./' + pageModule).then(() => {
    content.inert = false;
  }).catch(error => {
    console.error('Could not load the portfolio page', error);
    message.textContent = 'The page could not load. Refresh the page from the portfolio server.';
    serverLink.hidden = !['localhost', '127.0.0.1'].includes(location.hostname);
    notice.hidden = false;
  });
})();
