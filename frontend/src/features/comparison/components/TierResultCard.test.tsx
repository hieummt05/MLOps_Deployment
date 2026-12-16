import {render,screen} from "@testing-library/react";
import {expect,it} from "vitest";
import {TierResultCard} from "./TierResultCard";

it("distinguishes measured inference from HTTP total",()=>{
  render(<TierResultCard tier="pro" data={{version:"v2",confidence:0.7,emotion:"joy",http_ms:35,inference_time_ms:7}}/>);
  expect(screen.getByText("35.0 ms")).toBeVisible();
  expect(screen.getByText("7.0 ms")).toBeVisible();
  expect(screen.getByText("70.0%")).toBeVisible();
});
