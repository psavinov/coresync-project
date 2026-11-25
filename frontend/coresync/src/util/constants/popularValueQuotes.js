const POPULATE_VALUE_QUOTES = [
  {
    "quote": "Try not to become a man of success, but rather try to become a man of value.",
    "author": "Albert Einstein"
  },
  {
    "quote": "It’s not hard to make decisions when you know what your values are.",
    "author": "Roy E. Disney"
  },
  {
    "quote": "Your values are your current estimations of truth. They represent your answer to the question of how to live.",
    "author": "Steve Pavlina"
  },
  {
    "quote": "When your values are clear to you, making decisions becomes easier.",
    "author": "Roy E. Disney"
  },
  {
    "quote": "Values are like fingerprints. Nobody's are the same, but you leave them all over everything you do.",
    "author": "Elvis Presley"
  },
  {
    "quote": "Good values are like a magnet – they attract good people.",
    "author": "John Wooden"
  },
  {
    "quote": "To be yourself in a world that is constantly trying to make you something else is the greatest accomplishment.",
    "author": "Ralph Waldo Emerson"
  },
  {
    "quote": "A highly developed values system is like a compass. It serves as a guide to point you in the right direction when you are lost.",
    "author": "Idowu Koyenikan"
  },
  {
    "quote": "If you don’t stick to your values when they’re being tested, they’re not values: they’re hobbies.",
    "author": "Jon Stewart"
  },
  {
    "quote": "People who are clear on their values make better choices, and they are more likely to take actions that are in line with what they believe in.",
    "author": "Tony Hsieh"
  }
];

export const getRandomValueQuote = () => {
  return POPULATE_VALUE_QUOTES[Math.floor(Math.random() * POPULATE_VALUE_QUOTES.length)];
};