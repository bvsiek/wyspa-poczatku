# Otwarte pojemniki były zapisywane pod numerem typu przedmiotu zamiast pod unikalnym id pojemnika:
# przenoszenie między pojemnikami (np. z ciała potwora do plecaka) nie działało, a dwa takie same ciała się myliły.
import os, re
def run(root):
    p = os.path.join(root, 'src/container-manager.js'); s = open(p).read()
    if '__containerKey' not in s:
        s = re.sub(r'this\.__openedContainers\.(has|delete|set)\(container\.id', r'this.__openedContainers.\1(this.__containerKey(container)', s)
        s = s.replace('ContainerManager.prototype.closeContainer = function(container) {', '''ContainerManager.prototype.__containerKey = function(container) {

  /*
   * Function ContainerManager.__containerKey
   * Unique key of an opened container (the client refers to containers by this identifier)
   */

  if(container === this.depot) {
    return CONST.CONTAINER.DEPOT;
  }

  if(container === this.keyring) {
    return CONST.CONTAINER.KEYRING;
  }

  if(container.container && container.container.guid !== undefined) {
    return container.container.guid;
  }

  return container.id;

}

ContainerManager.prototype.closeContainer = function(container) {''', 1)
        open(p, 'w').write(s)
    # Pakiet przeniesienia między dwoma pojemnikami ma 18 bajtów, a bufor miał 17 (gubiona liczba sztuk)
    p = os.path.join(root, 'client/src/protocol.js'); s = open(p).read()
    s = s.replace('PacketWriter.call(this, CONST.PROTOCOL.CLIENT.THING_MOVE, 17);', 'PacketWriter.call(this, CONST.PROTOCOL.CLIENT.THING_MOVE, 18);')
    open(p, 'w').write(s)
    print('ok: container keys')
if __name__ == '__main__':
    import sys; run(sys.argv[1])
