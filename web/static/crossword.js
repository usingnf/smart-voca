// 2026-12-02 - 클로드 스마트 보카 - 웹 화면: 낱말 퍼즐 (가로·세로 단어가 글자를 공유, 뜻 단서를 보고 칸에 알파벳 입력, 정답 보기로 채점)
// 파일 위치: web/static/crossword.js

"use strict";

(function () {
  const SV_ = window.SV;
  const ACROSS = "가로";
  const DOWN = "세로";

  function countOptions(range) {
    const options = [];
    for (let value = range.min; value <= range.max; value += 1) {
      options.push(SV_.el("option", { value: String(value), text: `${value}개` }));
    }
    return options;
  }

  function cellKey(row, col) {
    return `${row},${col}`;
  }

  // 단어가 지나는 칸들의 키를 시작 칸부터 순서대로 돌려준다.
  function wordKeys(word) {
    const keys = [];
    for (let index = 0; index < word.length; index += 1) {
      const row = word.row + (word.direction === DOWN ? index : 0);
      const col = word.col + (word.direction === ACROSS ? index : 0);
      keys.push(cellKey(row, col));
    }
    return keys;
  }

  SV_.pages.crossword = function () {
    const range = SV_.state.meta.crossword_count;
    const countSelect = SV_.el("select", { id: "cw-count" }, countOptions(range));
    countSelect.value = String(range.default);
    const message = SV_.el("p", { class: "notice", "aria-live": "polite" });
    const area = SV_.el("div", { class: "crossword-area" });

    async function start() {
      message.className = "notice";
      message.textContent = "";
      try {
        const data = await SV_.api("/api/crossword/start", {
          method: "POST",
          body: { username: SV_.state.username, count: Number(countSelect.value) },
        });
        showBoard(data);
      } catch (error) {
        message.className = "notice error";
        message.textContent = error.message;
      }
    }

    function showBoard(data) {
      const boardMessage = SV_.el("p", { class: "notice", "aria-live": "polite" });
      const numbers = new Map();
      data.cells.forEach((cell) => {
        if (cell.number) {
          numbers.set(cellKey(cell.r, cell.c), cell.number);
        }
      });
      const activeKeys = new Set(data.cells.map((cell) => cellKey(cell.r, cell.c)));
      const words = data.words.map((word) => ({ ...word, keys: wordKeys(word) }));

      // 칸마다 입력 상자와 칸 요소를 기록하고, 칸을 지나는 단어 목록을 만든다.
      const cells = new Map();
      const grid = SV_.el("div", { class: "cw-grid" });
      grid.style.gridTemplateColumns = `repeat(${data.cols}, 2.2em)`;
      for (let row = 0; row < data.rows; row += 1) {
        for (let col = 0; col < data.cols; col += 1) {
          const key = cellKey(row, col);
          if (!activeKeys.has(key)) {
            grid.appendChild(SV_.el("div", { class: "cw-blank" }));
            continue;
          }
          const input = SV_.el("input", {
            type: "text",
            maxlength: "1",
            autocomplete: "off",
            class: "cw-input",
            "aria-label": `${row + 1}행 ${col + 1}열`,
          });
          const children = [];
          if (numbers.has(key)) {
            children.push(SV_.el("span", { class: "cw-num", text: String(numbers.get(key)) }));
          }
          children.push(input);
          const cell = SV_.el("div", { class: "cw-cell" }, children);
          grid.appendChild(cell);
          cells.set(key, { input, cell, row, col, key });
        }
      }

      const wordsAt = new Map();
      words.forEach((word) => {
        word.keys.forEach((key) => {
          if (!wordsAt.has(key)) {
            wordsAt.set(key, []);
          }
          wordsAt.get(key).push(word);
        });
      });

      // 지금 입력 중인 단어. 칸을 입력하면 이 단어의 다음 칸으로만 이동한다.
      let activeWord = null;
      function highlightWord(word) {
        cells.forEach((entry) => entry.cell.classList.remove("cw-active"));
        activeWord = word;
        if (word) {
          word.keys.forEach((key) => cells.get(key).cell.classList.add("cw-active"));
        }
      }

      function moveInWord(key, step) {
        if (!activeWord) {
          return;
        }
        const target = activeWord.keys[activeWord.keys.indexOf(key) + step];
        if (target !== undefined) {
          cells.get(target).input.focus();
        }
      }

      cells.forEach((entry) => {
        const { input, key } = entry;
        const candidates = wordsAt.get(key) || [];
        input.addEventListener("focus", () => {
          // 현재 단어가 이 칸을 지나면 그대로 둔다. 아니면 같은 방향의 단어를 고른다.
          if (!activeWord || !activeWord.keys.includes(key)) {
            const direction = activeWord ? activeWord.direction : null;
            highlightWord(candidates.find((word) => word.direction === direction) || candidates[0]);
          }
          input.select();
        });
        // 이미 선택된 칸을 다시 누르면 가로·세로 단어를 바꾼다 (두 단어가 지나는 칸에서만).
        input.addEventListener("mousedown", () => {
          if (document.activeElement === input && candidates.length === 2 && activeWord) {
            highlightWord(candidates.find((word) => word !== activeWord));
          }
        });
        input.addEventListener("input", () => {
          input.value = input.value.slice(-1).toLowerCase();
          if (input.value) {
            moveInWord(key, 1);
          }
        });
        input.addEventListener("keydown", (event) => {
          if (event.key === "Enter") {
            event.preventDefault();
            reveal();
          } else if (event.key === "Backspace" && !input.value) {
            event.preventDefault();
            moveInWord(key, -1);
          }
        });
      });

      // 단서 목록: 가로는 위쪽, 세로는 아래쪽. 정답 보기 뒤 맞힌 단어는 파란색, 아니면 빨간색으로 바뀐다.
      const clueNodes = new Map();
      function clueList(direction) {
        const items = words
          .filter((word) => word.direction === direction)
          .map((word) => {
            const node = SV_.el("li", { text: `${word.number}. ${word.clue} (${word.length}글자)` });
            clueNodes.set(`${word.direction}-${word.number}`, node);
            return node;
          });
        // 목록 번호(1., 2.)는 붙이지 않는다. 칸에 적힌 실제 번호만 보이게 ul을 쓴다.
        return SV_.el("ul", { class: "cw-clues" }, items);
      }
      const acrossClues = clueList(ACROSS);
      const downClues = clueList(DOWN);

      const revealButton = SV_.button("정답 보기 (Enter)", reveal, "primary");

      async function reveal() {
        const letters = [...cells.values()].map((entry) => ({ r: entry.row, c: entry.col, letter: entry.input.value.trim() }));
        try {
          const result = await SV_.api(`/api/crossword/${encodeURIComponent(data.puzzle_id)}/reveal`, {
            method: "POST",
            body: { letters },
          });
          showResult(result);
        } catch (error) {
          boardMessage.className = "notice error";
          boardMessage.textContent = error.message;
        }
      }

      function showResult(result) {
        highlightWord(null);
        const typedBy = new Map([...cells.values()].map((entry) => [entry.key, entry.input.value.trim()]));
        result.cells.forEach((cell) => {
          const key = cellKey(cell.r, cell.c);
          const entry = cells.get(key);
          if (!entry) {
            return;
          }
          const answer = SV_.el("span", {
            class: `cw-answer ${cell.is_correct ? "correct" : "wrong"}`,
            text: cell.letter.toUpperCase(),
            title: cell.is_correct ? "정답" : (typedBy.get(key) ? `내 답: ${typedBy.get(key).toUpperCase()}` : "빈칸"),
          });
          entry.input.replaceWith(answer);
        });
        result.words.forEach((word) => {
          const node = clueNodes.get(`${word.direction}-${word.number}`);
          if (node) {
            node.className = word.is_correct ? "clue-correct" : "clue-wrong";
            node.textContent += `  →  ${word.word.toUpperCase()}`;
          }
        });
        revealButton.disabled = true;
        boardMessage.className = "notice ok";
        boardMessage.textContent = `단어 ${result.solved} / ${result.words.length}개 완성 · 칸 ${result.score} / ${result.total}개 정답`;
      }

      area.replaceChildren(
        SV_.card([
          SV_.el("p", {
            class: "muted",
            text: "가로·세로 단어는 서로 글자를 공유합니다. 단서의 뜻을 보고 칸에 알파벳을 입력하세요. 입력하면 그 단어의 다음 칸으로 갑니다. 두 단어가 지나는 칸을 한 번 더 누르면 방향이 바뀝니다. 정답 보기는 한 번만 할 수 있습니다.",
          }),
          SV_.el("div", { class: "cw-layout" }, [
            grid,
            SV_.el("div", { class: "cw-clue-panel" }, [
              SV_.el("h3", { text: "가로" }),
              acrossClues,
              SV_.el("h3", { text: "세로" }),
              downClues,
            ]),
          ]),
          boardMessage,
          SV_.el("div", { class: "row end" }, [SV_.button("다시 하기", start, "ghost"), revealButton]),
        ]),
      );
      if (cells.size) {
        cells.values().next().value.input.focus();
      }
    }

    SV_.render([
      SV_.el("h2", { text: "낱말 퍼즐" }),
      SV_.card([
        SV_.el("p", { class: "muted", text: "뜻 단서를 보고 가로·세로 낱말을 맞히는 퍼즐입니다. 이 기능은 시험 기록에 남지 않습니다." }),
        SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "낱말 개수" }), countSelect]),
        message,
        SV_.el("div", { class: "row end" }, [SV_.button("시작", start, "primary")]),
      ]),
      area,
    ]);
  };
})();
