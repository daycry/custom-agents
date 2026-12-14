// What a browser returns from querySelectorAll: iterable, with length, item and forEach, but NO filter, map, find or some.
// A fake DOM that returns a plain Array hides every call that would throw in a real page.
export class FakeNodeList {
 #items
 constructor(items){
  this.#items=[...items]
  this.#items.forEach((item,index)=>{this[index]=item})
 }
 get length(){return this.#items.length}
 item(index){return this.#items[index]??null}
 forEach(callback,thisArg){this.#items.forEach((item,index)=>callback.call(thisArg,item,index,this))}
 entries(){return this.#items.entries()}
 keys(){return this.#items.keys()}
 values(){return this.#items.values()}
 [Symbol.iterator](){return this.#items[Symbol.iterator]()}
}
