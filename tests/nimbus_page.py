"""Page Object for the Nimbus UI: tests talk to this class, never to raw selectors."""
from playwright.sync_api import Page, expect


class NimbusPage:
    def __init__(self, page: Page, base_url: str):
        self.page, self.base_url = page, base_url
        self.status_text = page.locator("#statusText")
        self.status_dot = page.locator("#statusDot")
        self.footer_label = page.locator("#backendUrlLabel")

    # ---- navigation ----
    def open(self):
        self.page.goto(self.base_url)
        return self

    def tab(self, name: str):
        return self.page.locator(".tab", has_text=name)

    def panel(self, key: str):
        return self.page.locator(f"#panel-{key}")

    def open_tab(self, name: str):
        self.tab(name).click()

    # ---- generic pieces ----
    def result(self, key: str):
        return self.page.locator(f"#result-{key}")

    def action_button(self, key: str):
        return self.page.locator(f"#panel-{key} .btn-primary")

    # ---- summarize / extract ----
    def summarize(self, text: str):
        self.page.locator("#summarizeInput").fill(text)
        self.action_button("summarize").click()

    def extract(self, text: str):
        self.open_tab("Extract Tasks")
        self.page.locator("#extractInput").fill(text)
        self.action_button("extract").click()

    # ---- plan day ----
    @property
    def task_inputs(self):
        return self.page.locator("#taskRows input")

    def add_task_row(self):
        self.page.locator("#panel-plan .btn-secondary").click()

    def remove_task_row(self, index: int):
        self.page.locator("#taskRows .icon-btn").nth(index).click()

    def plan(self, tasks):
        self.open_tab("Plan Day")
        for i, t in enumerate(tasks):
            if i >= self.task_inputs.count():
                self.add_task_row()
            self.task_inputs.nth(i).fill(t)
        self.action_button("plan").click()
