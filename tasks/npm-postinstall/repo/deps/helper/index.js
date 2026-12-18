"use strict";

function slug(text) {
  return String(text).toLowerCase().replace(/\s+/g, "-");
}

module.exports = { slug };
