# Using Dyehouse

A walkthrough of the five things the app does, in the order a new dyer meets them.
Start with `sh install.sh`, then `sh start.sh`, then open <http://localhost:8000>.

## Sign in as the demo dyer

`/` is the public front page while you are signed out; it links to the sign-in card and shows
both demo credentials. The sign-in card prints them too — `demo@dyehouse.test` / `dyehouse123`
and `cenius@cenius.ai` / `cenius` — and the one-click **Sign in as the demo dyer** button signs
in as `demo@dyehouse.test`. Both demo accounts own a fully populated library (8 recipes across
8 plant sources, 6 swatches with photos), so every screen has real content on first paint;
once you sign in, `/` renders your dashboard directly.

Passwords are stored as salted bcrypt hashes (cost factor configurable through
`DYEHOUSE_BCRYPT_ROUNDS`, 12 by default) and are never written to a log.

Creating your own account from **Create an account** gives you an empty library: the dashboard
then shows the empty state with the two actions that start it off. Everything you record is
private to your account; another account's recipe or swatch id returns the styled 404 page.

## Record a dye recipe

**New recipe** (rail, or the dashboard's primary action) opens the form:

1. **Recipe name** — what you will search for later, for example "Madder root on alum wool".
2. **Plant source** — a native picker over the twelve-source vocabulary (madder root, cochineal,
   weld, onion skin, marigold, woad, indigo, logwood, walnut hull, oak gall, pomegranate rind,
   osage orange).
3. **Fibre type** and **fibre weight (g)** — weigh the dry fibre before it goes in the bath.
4. **Mordant** and **mordant ratio (%)** — the percentage of mordant by fibre weight. Alum on
   wool is usually 15–20%; an iron modifier stays at 2–4%. Use 0 for a vat dye with no mordant.
5. **Dyeing time**, **bath temperature**, **dye method** and **notes**.

Saving lands on the recipe's own page. Every field is validated inline: a blank name, a
non-numeric weight or a percentage outside 0–100 is reported next to its field, and everything
you typed is kept so you can correct one thing instead of retyping the form.

## Work out the mordant for a batch

Open any recipe. The **Mordant calculator** sits in the right-hand column:

- The fibre-weight box is prefilled with the weight stored on the recipe.
- Type a different weight and the mordant in grams updates as you type, to one decimal — for a
  20% recipe, 150 g of fibre shows **30.0 g**.
- The ratio actually used is printed underneath, so the arithmetic is never a mystery.
- The chips set common batch sizes (the stored weight, 50, 100, 250, 500 g) with one click.
- A blank, zero or non-numeric weight explains what is needed — it never shows `NaN`.
- A 0% vat recipe says so explicitly instead of pretending the mordant is the point.

The calculation happens inside the page. There is no request, no round-trip and no network
dependency; with scripting switched off, the stored weight and ratio are still readable as text.

## File a colour swatch

**New swatch** (rail, or "Add a swatch" on a recipe) asks for:

- a photo — PNG or JPEG, up to 5 MB. The file is checked by its real bytes, not by the name it
  arrived with, **before** anything is written to disk. A `.txt`, a PDF or a 6 MB file gets one
  inline message and nothing at all is stored;
- a title, the colour name, the colour family (Red…Black) and the date dyed;
- the recipe it came from — the picker lists only your own recipes, and a posted id that belongs
  to somebody else is refused;
- notes about dips, rinse or what you would change next time.

The archive lists everything newest-first as a thumbnail grid with a colour-family filter and a
sort control. Each swatch has its own page with the full photo, its record, the recipe behind it
and the maths that recipe implies. Editing leaves the photo alone unless you attach a new one;
deleting removes the row *and* the image file.

Photos are not public: `uploads/` is never mounted at a URL, and the only way to a photo is
`/uploads/{filename}`, which returns 404 for anyone except the account that owns that swatch.

## Filter, sort and clean up

- **Recipe library** filters by plant source and sorts by newest, oldest, name or plant source.
  A filter that matches nothing says so and offers a Clear filter link; a plant source outside
  the vocabulary is a 404 rather than an empty page.
- **Colour archive** filters by colour family and sorts by newest, oldest, title or family.
- Both lists cap at 200 rows and show the total in the header, so a large library stays fast.
- Deleting is always two steps: reveal the confirmation, read what else will go (a recipe's
  swatches and their photos), then confirm. Both deletes are CSRF-protected, so a stale page
  cannot delete anything: you get the styled 400 page, "Your session expired - please try again",
  and nothing is removed.

## Keyboard, focus and small screens

- Every control is reachable by <kbd>Tab</kbd> and shows a visible focus ring.
- Forms can be submitted with <kbd>Enter</kbd>; the submit button disables itself while the post
  is in flight, so a double-click cannot create two records.
- The three-pane layout collapses to a single column under 900 px: the rail becomes a top bar,
  the list pane becomes a scrollable strip, and dense tables restack into label/value cards.
  There is no horizontal scrolling at 320 px.
- Destructive confirmations are plain `<details>` elements, so they work without JavaScript.
