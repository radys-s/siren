"use strict";

function add(a, b) {
  return a - b;
}

function slug(text) {
  const helper = require("helper");
  return helper.slug(text);
}

module.exports = { add, slug };
