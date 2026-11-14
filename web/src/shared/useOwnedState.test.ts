import {act,renderHook} from "@testing-library/react";
import {describe,it,expect} from "vitest";
import {useOwnedState} from "./useOwnedState";

describe("useOwnedState",()=>{
 it("masks old-owner data synchronously and ignores old setters after a switch",()=>{
  const {result,rerender}=renderHook(({owner})=>useOwnedState(owner,[] as string[]),{initialProps:{owner:"owner-A"}});
  act(()=>result.current[1](["PRIVATE_A"]));const oldSetter=result.current[1];
  rerender({owner:"owner-B"});expect(result.current[0]).toEqual([]);
  act(()=>result.current[1](["CURRENT_B"]));act(()=>oldSetter(["LATE_PRIVATE_A"]));
  expect(result.current[0]).toEqual(["CURRENT_B"]);
 });
 it("applies functional updates to the current owner only and does not restore a previous scope",()=>{
  const {result,rerender}=renderHook(({owner})=>useOwnedState(owner,0),{initialProps:{owner:"A"}});
  act(()=>result.current[1](n=>n+3));expect(result.current[0]).toBe(3);
  rerender({owner:"B"});act(()=>result.current[1](n=>n+1));expect(result.current[0]).toBe(1);
  rerender({owner:"A"});expect(result.current[0]).toBe(0);
 });
});

it("does not restore an old scope even if the intervening scope never wrote",()=>{
 const {result,rerender}=renderHook(({owner})=>useOwnedState(owner,""),{initialProps:{owner:"A"}});
 act(()=>result.current[1]("STALE_A"));rerender({owner:"B"});rerender({owner:"A"});expect(result.current[0]).toBe("");
});

it("never revives a setter captured before leaving and returning to the same owner key",()=>{
 const {result,rerender}=renderHook(({owner})=>useOwnedState(owner,""),{initialProps:{owner:"A"}});
 const old=result.current[1];act(()=>old("OLD_A"));rerender({owner:"B"});rerender({owner:"A"});act(()=>result.current[1]("CURRENT_A"));act(()=>old("LATE_OLD_A"));expect(result.current[0]).toBe("CURRENT_A");
});
