import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import ServerNotice from "./ServerNotice";

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const up = () => Promise.resolve(new Response(JSON.stringify({ status: "ok" })));
const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
const status = () => screen.getByRole("status");

test("stays quiet when the server answers at once", async () => {
  vi.stubGlobal("fetch", vi.fn(up));
  render(<ServerNotice />);

  await wait(5_000);

  expect(status()).toBeEmptyDOMElement();
});

test("says the server is waking up until it answers", async () => {
  const fetch = vi.fn(up);
  // A sleeping host first fails with a gateway error.
  fetch.mockImplementationOnce(() => Promise.resolve(new Response("", { status: 502 })));
  fetch.mockImplementationOnce(
    () => new Promise((resolve) => setTimeout(() => void up().then(resolve), 40_000)),
  );
  vi.stubGlobal("fetch", fetch);
  render(<ServerNotice />);

  await wait(3_500);
  expect(status()).toHaveTextContent("Waking up the server");
  await wait(45_000);

  expect(status()).toBeEmptyDOMElement();
});

test("gives up after a while and can try again", async () => {
  const fetch = vi.fn<() => Promise<Response>>(() =>
    Promise.reject(new TypeError("Failed to fetch")),
  );
  vi.stubGlobal("fetch", fetch);
  render(<ServerNotice />);

  await wait(95_000);
  expect(status()).toHaveTextContent("The server is not responding.");
  fetch.mockImplementation(up);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await wait(0);

  expect(status()).toBeEmptyDOMElement();
});

test("checks again when an old tab comes back", async () => {
  const fetch = vi.fn(up);
  vi.stubGlobal("fetch", fetch);
  render(<ServerNotice />);
  await wait(0);

  fireEvent.focus(window);
  expect(fetch).toHaveBeenCalledTimes(1);
  await wait(11 * 60_000);
  fireEvent.focus(window);
  await wait(0);

  expect(fetch).toHaveBeenCalledTimes(2);
});
