module.exports = {
  content: {
    relative: true,
    files: ["../templates/**/*.html", "../src/**/*.py"],
  },
  theme: {
    extend: {
      colors: {
        porvenir: {
          orange: "#FC802A",
          "orange-hover": "#FB6903",
          yellow: "#FABC2D",
          wash: "#FEF4DC",
          green: "#3E6A27",
          mid: "#517C13",
          leaf: "#8BAF43",
          white: "#FFFFFF",
          surface: "#FAFAFA",
          line: "#E9E9E9",
          body: "#565656",
          dark: "#404040",
        },
      },
    },
  },
};
