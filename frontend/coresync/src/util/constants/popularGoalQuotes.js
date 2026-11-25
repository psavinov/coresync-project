const POPULATE_GOAL_QUOTES = [
  {
    "quote": "A goal properly set is halfway reached.",
    "author": "Zig Ziglar"
  },
  {
    "quote": "The tragedy in life doesn't lie in not reaching your goal. The tragedy lies in having no goals to reach.",
    "author": "Benjamin Mays"
  },
  {
    "quote": "Setting goals is the first step in turning the invisible into the visible.",
    "author": "Tony Robbins"
  },
  {
    "quote": "You are never too old to set another goal or to dream a new dream.",
    "author": "C.S. Lewis"
  },
  {
    "quote": "Goals are dreams with deadlines.",
    "author": "Diana Scharf"
  },
  {
    "quote": "The trouble with not having a goal is that you can spend your life running up and down the field and never score.",
    "author": "Bill Copeland"
  },
  {
    "quote": "Goals determine what you're going to be.",
    "author": "Julius Erving"
  },
  {
    "quote": "Goals allow you to control the direction of change in your favor.",
    "author": "Brian Tracy"
  },
  {
    "quote": "The more intensely we feel about an idea or a goal, the more assuredly the idea, buried deep in our subconscious, will direct us along the path to its fulfillment.",
    "author": "Earl Nightingale"
  },
  {
    "quote": "If you want to live a happy life, tie it to a goal, not to people or things.",
    "author": "Albert Einstein"
  }
];

export const getRandomGoalQuote = () => {
  return POPULATE_GOAL_QUOTES[Math.floor(Math.random() * POPULATE_GOAL_QUOTES.length)];
};
