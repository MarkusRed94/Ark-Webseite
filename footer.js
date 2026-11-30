(function () {
  var footer = document.createElement("footer");
  footer.className = "seiten-fusszeile";

  footer.innerHTML =
    '<p>' +
      'Verantwortlich für diese Webseite: ' +
      '<a href="https://github.com/MarkusRed94/Ark-Webseite" target="_blank" rel="noopener noreferrer">MarkusRed94</a>' +
    '</p>';

  document.body.appendChild(footer);
})();