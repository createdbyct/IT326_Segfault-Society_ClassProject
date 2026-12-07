// Home page heroes. Change HERO_DEFAULT to pick the one the site uses.
// Only the question hero works with the real backend right now. The ruler, board and deck heroes
// (RulerHero.jsx, BoardHero.jsx, DeckHero.jsx) need class titles, departments and review counts the
// backend doesn't send yet, so they're left out of this list.
import QuestionHero from './QuestionHero.jsx';

export const HEROES = { question: QuestionHero };
export const HERO_DEFAULT = 'question';
