import Data from "./data"
import FontSelector from "./font-selector"
import LanguagePicker from "./language-selector"
import MobileMenu from "./mobile-menu"
import Navigation from "./navigation"
import ProgressSaver from "./progress-saver"
import Bookshelf from "./bookshelf"
import Search from "./search"
import ThemeSelector from "./theme-selector"

window.addEventListener("load", () => {
    Data.initialize();
    ProgressSaver.initialize();
    Bookshelf.initialize();

    const fontSelector = new FontSelector();
    const languagePicker = new LanguagePicker();
    const themeSelector = new ThemeSelector();
    const navButtons = new Navigation();
    const mobileMenu = new MobileMenu();
    Search.initialize();
})
