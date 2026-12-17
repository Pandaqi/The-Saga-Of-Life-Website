export default class LanguagePicker {
  constructor()
  {
    this.setup();
  }

  setup()
  {
    const languageBtns = Array.from(document.getElementsByClassName('changeLanguageBtn'));
    const languageMenu = document.getElementById('language-picker');
    if(!languageMenu) { return console.error("Can't load language picker without UI"); }

    const open = () => {
      languageMenu.style.display = 'block';
      languageMenu.setAttribute('aria-hidden', 'false');
      document.body.style.overflow = 'hidden';
    };

    const close = () => {
      languageMenu.style.display = 'none';
      languageMenu.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
    };

    for(const btn of languageBtns)
    {
      btn.addEventListener('click', (ev) => {
        const isVisible = (languageMenu.style.display == 'block');
        if(isVisible) { close(); } else { open(); }
      });
    }

    const closeBtn = document.getElementById('languagePickerClose');
    if(closeBtn) { closeBtn.addEventListener('click', close); }

    // Clicking the dark backdrop (the menu itself, not its content) closes it.
    languageMenu.addEventListener('click', (event) => {
      if(event.target === languageMenu) { close(); }
    });

    document.addEventListener('keydown', (event) => {
      if(event.key === 'Escape' && languageMenu.style.display === 'block') { close(); }
    });
  }
}
