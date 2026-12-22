// Troca a imagem parada pelo GIF só quando a pessoa pede.
// Sem JavaScript, o link abre o GIF direto.
(() => {
  const link = document.querySelector('#demo-toggle');
  const image = document.querySelector('#demo-image');
  if (!link || !image) return;

  const still = { src: image.src, alt: image.alt };
  const gif = {
    src: link.href,
    alt: 'Gravação da tela de demonstração com três mensagens: Pix urgente, falso banco e link falso.',
  };
  const playLabel = link.textContent;

  const button = document.createElement('button');
  button.type = 'button';
  button.id = link.id;
  button.className = link.className;
  button.textContent = playLabel;
  link.replaceWith(button);

  let playing = false;
  const show = (picture, label) => {
    image.src = picture.src;
    image.alt = picture.alt;
    button.textContent = label;
  };

  button.addEventListener('click', () => {
    playing = !playing;
    if (!playing) return show(still, playLabel);

    button.textContent = 'Carregando a gravação';
    const loader = new Image();
    loader.onload = () => playing && show(gif, 'Parar a gravação');
    loader.onerror = () => {
      playing = false;
      button.textContent = 'Não carregou. Tentar de novo';
    };
    loader.src = gif.src;
  });
})();
