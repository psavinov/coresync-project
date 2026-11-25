const POPULATE_ACTION_QUOTES = [
  {
    "quote": "The path to success is to take massive, determined action.",
    "author": "Tony Robbins"
  },
  {
    "quote": "Success seems to be connected with action. Successful people keep moving. They make mistakes, but they don't quit.",
    "author": "Conrad Hilton"
  },
  {
    "quote": "An idea not coupled with action will never get any bigger than the brain cell it occupied.",
    "author": "Arnold H. Glasow"
  },
  {
    "quote": "The future depends on what you do today.",
    "author": "Mahatma Gandhi"
  },
  {
    "quote": "Do not wait to strike till the iron is hot, but make it hot by striking.",
    "author": "William Butler Yeats"
  },
  {
    "quote": "Action is the foundational key to all success.",
    "author": "Pablo Picasso"
  },
  {
    "quote": "You don't have to be great to start, but you have to start to be great.",
    "author": "Zig Ziglar"
  },
  {
    "quote": "The only limit to our realization of tomorrow will be our doubts of today. Let us move forward with strong and active faith.",
    "author": "Franklin D. Roosevelt"
  },
  {
    "quote": "The man who moves a mountain begins by carrying away small stones.",
    "author": "Confucius"
  },
  {
    "quote": "Inaction breeds doubt and fear. Action breeds confidence and courage. If you want to conquer fear, do not sit home and think about it. Go out and get busy.",
    "author": "Dale Carnegie"
  }
];

export const getRandomActionQuote = () => {
  return POPULATE_ACTION_QUOTES[Math.floor(Math.random() * POPULATE_ACTION_QUOTES.length)];
};
