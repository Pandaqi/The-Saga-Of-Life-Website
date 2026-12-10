import FONT_LIBRARY from "./font-dictionary"
import Data from "./data"

export default class FontSelector 
{
  defaultFallback: string;
  defaultFont: string;
  font: string;

  constructor()
  {
    // definitely want a book font, I think this one looks most suitable for "De Levenssaga"-style
    this.defaultFallback = "georgia";
    this.defaultFont = "gentium" 
    this.font = this.defaultFont;
    this.setup();
  }

  setup()
  {
    this.loadSelectedFont();
    this.setupUI();
  }

  loadSelectedFont()
  {
    let finalFont = (Data.getSelectedFont() || this.defaultFont) || this.defaultFallback;
    const fontIsValid = FONT_LIBRARY.includes(finalFont);
    // Every font is self-hosted. Selecting a font only changes the body class;
    // the browser downloads the one family it needs from this site.
    const styleClass = "font-" + finalFont;
    // The default class is rendered by Hugo, so adding it again would force a
    // full-document style recalculation on load. Only touch the class list
    // when the reader actually picked another font.
    if (!document.body.classList.contains(styleClass)) {
      document.body.classList.remove("font-gentium");
      document.body.classList.add(styleClass);
    }

    this.font = finalFont;
    Data.setSelectedFont(this.font);
  }

  setupUI()
  {
    const fontBtns = Array.from(document.getElementsByClassName('changeFontBtn')) as HTMLButtonElement[];
    const fontMenu = document.getElementById('font-menu');
    if(!fontMenu) { return console.error("Can't load font picker without UI"); }

    const closeMenu = () => {
      fontMenu.style.display = 'none';
      document.body.style.overflow = 'scroll';
    };

    for(const btn of fontBtns)
    {
      btn.addEventListener('click', function(ev) {
        const isVisible = (fontMenu.style.display == 'block');
        if(isVisible)
        {
          closeMenu();
        } else {
          fontMenu.style.display = 'block';
          document.body.style.overflow = 'hidden';
        }
      })
    }

    // The picker has its own close button, so a reader can leave without
    // choosing another font.
    const closeBtn = document.getElementById('fontMenuClose');
    if(closeBtn) { closeBtn.addEventListener('click', closeMenu); }

    document.addEventListener('keydown', (event) => {
      if(event.key === 'Escape' && fontMenu.style.display === 'block') { closeMenu(); }
    });

    const fontSelectors = Array.from(document.getElementsByClassName('font-select-btn')) as HTMLButtonElement[];
    const fontSelectorsById = {};
    for(const btn of fontSelectors)
    {
      fontSelectorsById[btn.name] = btn;

      btn.addEventListener('click', (ev) => {
        Data.setSelectedFont( btn.getAttribute("name") );
        window.location.reload()
      })
    }

    const font = Data.getSelectedFont();
    const fontSelectorButton = fontSelectorsById[font];
    if(!fontSelectorButton) { return console.error("Cannot find button corresponding to selected font (which is " + font + ")"); }
    fontSelectorButton.classList.add("currently-active");
    fontSelectorButton.setAttribute("aria-pressed", "true");
  }
}

