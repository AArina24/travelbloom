"use strict";

// Диаграммы рисуются в SVG на основе данных API.
const SVG_NS = "http://www.w3.org/2000/svg";
const numberFormat = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 1 });
const moneyFormat = new Intl.NumberFormat("ru-RU", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });

function svgElement(tag, attributes = {}, text = "") {
  const element = document.createElementNS(SVG_NS, tag);
  Object.entries(attributes).forEach(([name, value]) => element.setAttribute(name, value));
  if (text) element.textContent = text;
  return element;
}

function activateWithKeyboard(element, action) {
  element.addEventListener("click", action);
  element.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      action();
    }
  });
}

function initAtlas() {
  const choices = [...document.querySelectorAll(".map-choices button")];
  const pins = [...document.querySelectorAll(".map-pin")];
  const routes = [...document.querySelectorAll("[data-route-to]")];
  if (!choices.length) return;

  // Обновляем карточку выбранного города.
  function selectPlace(place) {
    const choice = choices.find(item => item.dataset.place === place);
    if (!choice) return;
    choices.forEach(item => item.setAttribute("aria-pressed", String(item === choice)));
    pins.forEach(pin => {
      const selected = pin.dataset.place === place;
      pin.classList.toggle("is-active", selected);
      pin.setAttribute("aria-pressed", String(selected));
    });
    routes.forEach(route => route.classList.toggle("is-active", route.dataset.routeTo === place));
    document.getElementById("landmark-city").textContent = choice.dataset.city;
    document.getElementById("landmark-title").textContent = choice.dataset.landmark;
    document.getElementById("landmark-description").textContent = choice.dataset.description;
    const image = document.getElementById("landmark-image");
    image.src = choice.dataset.image;
    image.alt = choice.dataset.landmark;
    // Размещаем подпись рядом с точкой на карте.
    const pin = pins.find(item => item.dataset.place === place);
    const dot = pin.querySelector(".pin-dot");
    const annotation = document.getElementById("map-annotation");
    const label = annotation.querySelector("text");
    const box = annotation.querySelector("rect");
    const title = choice.dataset.landmark;
    const width = Math.min(210, Math.max(90, title.length * 7.5 + 20));
    const cx = Number(dot.getAttribute("cx"));
    const cy = Number(dot.getAttribute("cy"));
    const x = cx + width + 14 < 900 ? cx + 12 : cx - width - 12;
    const y = Math.max(4, cy - 36);
    box.setAttribute("x", x);
    box.setAttribute("y", y);
    box.setAttribute("width", width);
    label.setAttribute("x", x + 10);
    label.setAttribute("y", y + 18);
    label.textContent = title;
  }
  choices.forEach(choice => choice.addEventListener("click", () => selectPlace(choice.dataset.place)));
  pins.forEach(pin => activateWithKeyboard(pin, () => selectPlace(pin.dataset.place)));
  selectPlace("rome");
}

// Пересчитываем сумму при изменении параметров.
function initCalculator() {
  const tour = document.getElementById("calc-tour");
  if (!tour) return;
  const people = document.getElementById("calc-people");
  const hotel = document.getElementById("calc-hotel");
  const nights = document.getElementById("calc-nights");
  const car = document.getElementById("calc-car");
  const total = document.getElementById("calc-total");
  const breakdown = document.getElementById("calc-breakdown");

  function bounded(input, min, max) {
    const value = Number.parseInt(input.value, 10);
    return Number.isFinite(value) ? Math.min(max, Math.max(min, value)) : min;
  }
  function calculate() {
    const option = tour.selectedOptions[0];
    if (!option) {
      total.textContent = "Нет туров";
      return;
    }
    const travelers = bounded(people, 1, 20);
    const base = Number(option.dataset.price) * travelers;
    const accommodation = Number(hotel.value) * bounded(nights, 0, 30) * travelers;
    const rental = bounded(car, 0, 30) * 45;
    total.textContent = moneyFormat.format(base + accommodation + rental);
    breakdown.textContent = "Тур " + moneyFormat.format(base) + " · Отель " +
      moneyFormat.format(accommodation) + " · Авто " + moneyFormat.format(rental);
  }
  function setNights() {
    const option = tour.selectedOptions[0];
    if (option) {
      const days = (Date.parse(option.dataset.end) - Date.parse(option.dataset.start)) / 86400000;
      nights.value = Number.isFinite(days) ? Math.min(30, Math.max(0, Math.round(days))) : 0;
    }
    calculate();
  }
  tour.addEventListener("change", setNights);
  [people, hotel, nights, car].forEach(field => field.addEventListener("input", calculate));
  [people, nights, car].forEach(field => field.addEventListener("change", () => {
    field.value = bounded(field, Number(field.min), Number(field.max));
    calculate();
  }));
  setNights();
}

function initBookingForms() {
  const formatMoney = new Intl.NumberFormat("ru-RU", {
    style: "currency", currency: "EUR", maximumFractionDigits: 0
  });

  document.querySelectorAll(".booking-form").forEach(form => {
    const date = form.querySelector('[name="check_in_date"]');
    const nights = form.querySelector('[name="nights"]');
    const hotel = form.querySelector('[name="hotel"]');
    const transport = form.querySelector('[name="transport"]');
    const travelers = form.querySelector('[name="travelers"]');
    const total = form.querySelector("[data-booking-total]");
    const tourPrice = Number(form.dataset.tourPrice) || 0;

    function updateNightsLimit() {
      const remainingDays = (Date.parse(form.dataset.end) - Date.parse(date.value)) / 86400000;
      const maximum = Number.isFinite(remainingDays) ? Math.min(30, Math.max(0, Math.floor(remainingDays))) : 0;
      const hasHotel = Boolean(hotel.value);
      nights.readOnly = !hasHotel;
      nights.min = hasHotel ? "1" : "0";
      nights.max = String(maximum);
      if (!hasHotel) {
        nights.value = "0";
      } else {
        nights.value = String(Math.max(1, Math.min(maximum || 1, Number(nights.value) || 1)));
      }
    }

    function updateTotal() {
      const people = Math.max(1, Math.min(20, Number.parseInt(travelers.value, 10) || 1));
      const nightsCount = hotel.value ? Math.max(1, Number.parseInt(nights.value, 10) || 1) : 0;
      const hotelRate = Number(hotel.selectedOptions[0]?.dataset.rate) || 0;
      const transportRate = Number(transport.selectedOptions[0]?.dataset.price) || 0;
      total.textContent = formatMoney.format((tourPrice + hotelRate * nightsCount + transportRate) * people);
    }

    date.addEventListener("change", () => {
      if (!date.value) date.value = form.dataset.start;
      updateNightsLimit();
      updateTotal();
    });
    hotel.addEventListener("change", () => {
      updateNightsLimit();
      updateTotal();
    });
    nights.addEventListener("input", updateTotal);
    travelers.addEventListener("input", updateTotal);
    transport.addEventListener("change", updateTotal);
    updateNightsLimit();
    updateTotal();
  });
}

function barChart(containerId, detailId, labels, values, formatValue, fixedMax) {
  const container = document.getElementById(containerId);
  const detail = document.getElementById(detailId);
  if (!labels.length) {
    detail.textContent = "Пока нет данных.";
    return;
  }
  const count = Math.min(labels.length, 10);
  const height = count * 34 + 10;
  const svg = svgElement("svg", { viewBox: "0 0 440 " + height, role: "group", "aria-label": "Диаграмма" });
  const maximum = fixedMax || Math.max(...values.slice(0, count), 1);
  const items = [];
  function select(index) {
    items.forEach((item, position) => {
      item.classList.toggle("is-selected", position === index);
      item.setAttribute("aria-pressed", String(position === index));
    });
    detail.textContent = labels[index] + " · " + formatValue(values[index]) +
      (labels.length > count ? " · Показано " + count + " из " + labels.length : "");
  }
  for (let index = 0; index < count; index++) {
    const value = Math.max(0, Number(values[index]) || 0);
    const y = index * 34 + 5;
    const item = svgElement("g", {
      class: "chart-item", tabindex: "0", role: "button",
      "aria-label": labels[index] + ": " + formatValue(value)
    });
    item.append(
      svgElement("text", { x: 2, y: y + 18, class: "chart-label" }, labels[index]),
      svgElement("rect", { x: 120, y: y + 3, width: 235, height: 19, rx: 7, fill: "#fce0ed" }),
      svgElement("rect", { x: 120, y: y + 3, width: Math.min(235, value / maximum * 235), height: 19, rx: 7, class: "chart-bar" }),
      svgElement("text", { x: 435, y: y + 18, class: "chart-value", "text-anchor": "end" }, formatValue(value))
    );
    activateWithKeyboard(item, () => select(index));
    item.addEventListener("mouseenter", () => select(index));
    item.addEventListener("focus", () => select(index));
    items.push(item);
    svg.append(item);
  }
  container.append(svg);
  select(0);
}

function seasonChart(labels, percentages, counts) {
  const container = document.getElementById("chart-seasons");
  const detail = document.getElementById("detail-seasons");
  const colors = ["#ff83b5", "#ffb3d1", "#e85e9e", "#d18fb6"];
  const svg = svgElement("svg", { viewBox: "0 0 160 160", "aria-hidden": "true" });
  svg.append(svgElement("circle", { cx: 80, cy: 80, r: 57, fill: "none", stroke: "#fce0ed", "stroke-width": 20 }));
  const circumference = 2 * Math.PI * 57;
  let offset = 0;
  percentages.forEach((value, index) => {
    const length = Math.max(0, value) / 100 * circumference;
    if (length > 0) {
      svg.append(svgElement("circle", {
        cx: 80, cy: 80, r: 57, fill: "none", stroke: colors[index],
        "stroke-width": 20, "stroke-dasharray": length + " " + (circumference - length),
        "stroke-dashoffset": -offset, transform: "rotate(-90 80 80)"
      }));
    }
    offset += length;
  });
  const legend = document.createElement("div");
  legend.className = "season-legend";
  const buttons = [];
  function select(index) {
    buttons.forEach((button, position) => button.setAttribute("aria-pressed", String(position === index)));
    detail.textContent = labels[index] + " · " + numberFormat.format(percentages[index]) +
      "% · заявок " + numberFormat.format(counts[index]);
  }
  labels.forEach((label, index) => {
    const button = document.createElement("button");
    button.type = "button";
    const dot = document.createElement("span");
    dot.className = "legend-dot";
    dot.style.backgroundColor = colors[index];
    const text = document.createElement("span");
    text.textContent = label + " · " + numberFormat.format(percentages[index]) + "%";
    button.append(dot, text);
    button.addEventListener("click", () => select(index));
    buttons.push(button);
    legend.append(button);
  });
  container.append(svg, legend);
  select(0);
}

async function initCharts() {
  if (!document.getElementById("charts")) return;
  try {
    const response = await fetch("/api/stats/");
    if (!response.ok) throw new Error("Statistics unavailable");
    const stats = await response.json();
    barChart("chart-prices", "detail-prices", stats.labels, stats.prices, value => moneyFormat.format(value));
    barChart("chart-popularity", "detail-popularity", stats.labels, stats.popularity, value => numberFormat.format(value));
    barChart("chart-ratings", "detail-ratings", stats.country_labels, stats.country_ratings, value => numberFormat.format(value) + " / 10", 10);
    seasonChart(stats.seasons, stats.season_percent, stats.season_counts);
  } catch (error) {
    document.getElementById("chart-error").hidden = false;
  }
}

function initTourList() {
  const button = document.getElementById("more-tours");
  if (!button) return;
  const cards = [...document.querySelectorAll("#tour-grid .tour-card")];
  if (cards.length <= 6) return;
  let expanded = false;
  function update() {
    cards.slice(6).forEach(card => { card.hidden = !expanded; });
    button.textContent = expanded ? "Свернуть каталог" : "Показать ещё туры";
    button.setAttribute("aria-expanded", String(expanded));
  }
  button.hidden = false;
  button.addEventListener("click", () => { expanded = !expanded; update(); });
  update();
}

document.addEventListener("DOMContentLoaded", () => {
  initAtlas();
  initBookingForms();
  initCalculator();
  initCharts();
  initTourList();
});
