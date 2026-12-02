// 2026-12-02 - 클로드 스마트 보카 - 시험 조건 입력 칸 (시험 화면과 내 계정의 시험 기본값이 같이 씀, VOCA-FR-061·062)
// 파일 위치: web/static/exam_form.js

"use strict";

(function () {
  const SV_ = window.SV;

  function optionRange(range) {
    const options = [];
    for (let value = range.min; value <= range.max; value += range.step) {
      options.push(SV_.el("option", { value: String(value), text: `${value}문항` }));
    }
    return options;
  }

  // 체크박스 하나. name이 "fav"면 폼 전송용 이름을 붙이지 않는다.
  function checkBox(name, value, checked, label) {
    const input = SV_.el("input", { type: "checkbox", name, value, checked: checked || null });
    if (name === "fav") {
      input.removeAttribute("name");
    }
    return { node: SV_.el("label", { class: "check" }, [input, " ", label || value]), input };
  }

  // exam: 계정의 시험 기본값 (GET /api/me/prefs의 exam_* 필드). meta: GET /api/meta 응답.
  // 반환: nodes(화면에 넣을 줄들), values()(현재 고른 값), validate()(빈 칸이 있으면 안내 문구, 없으면 "")
  SV_.buildExamForm = function (exam, meta) {
    const countSelect = SV_.el("select", { id: "exam-count" }, optionRange(meta.exam_count));
    countSelect.value = String(exam.exam_count);
    const directionSelect = SV_.el("select", { id: "exam-direction" },
      meta.directions.map((item) => SV_.el("option", { value: item, text: item })));
    directionSelect.value = exam.exam_direction;

    const kindBoxes = meta.kinds.map((kind) => checkBox("kind", kind, exam.exam_kinds.includes(kind)));
    const posBoxes = meta.pos_order.map((key) =>
      checkBox("pos", key, exam.exam_pos_keys.includes(key), SV_.posLabel(key)));
    const favoriteBox = checkBox("fav", "favorites", exam.exam_favorites_only, "즐겨찾기 단어만 출제");

    function checkedValues(boxes) {
      return boxes.filter((box) => box.input.checked).map((box) => box.input.value);
    }

    function values() {
      return {
        exam_count: Number(countSelect.value),
        exam_direction: directionSelect.value,
        exam_kinds: checkedValues(kindBoxes),
        exam_pos_keys: checkedValues(posBoxes),
        exam_favorites_only: favoriteBox.input.checked,
      };
    }

    function validate() {
      const current = values();
      if (!current.exam_kinds.length) {
        return "문제 유형을 하나 이상 고르세요.";
      }
      if (!current.exam_pos_keys.length) {
        return "출제할 품사를 하나 이상 고르세요.";
      }
      return "";
    }

    const nodes = [
      SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "문항 수" }), countSelect]),
      SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "시험 방향" }), directionSelect]),
      SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "문제 유형" }),
        SV_.el("div", { class: "checks" }, kindBoxes.map((box) => box.node))]),
      SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "품사" }),
        SV_.el("div", { class: "checks" }, posBoxes.map((box) => box.node))]),
      SV_.el("div", { class: "form-row" }, [SV_.el("label", { text: "조건" }),
        SV_.el("div", { class: "checks" }, [favoriteBox.node])]),
    ];
    return { nodes, values, validate };
  };
})();
