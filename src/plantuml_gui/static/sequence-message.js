// State for the add-message interaction flow
let isAddMessageActive = false;
let firstClickCoordinates = null;
let secondClickCoordinates = null;
let messageOrigin = null;
let messageArrowType = '->';

// Reusable SVG overlay elements (created once, moved on each frame)
let indicatorCircle = null;
let ghostLine = null;
let ghostArrow = null;
let ghostArrowTail = null;
let ghostSelfPath = null;

// --- Arrow type helpers ---

function isBidirectionalArrow(t) {
    return t === '<->' || t === '<-->';
}

function isDashedArrow(t) {
    return t === '-->' || t === '<-->';
}

// --- Lifeline detection ---

// Ghost arrow snaps to closest lifeline wherever the cursor is in the diagram.
// Returns null only when there are no lifelines. Ties go to the first one.
function findClosestLifeline(x, participantLifelines) {
    let closest = null;
    for (const lifeline of participantLifelines) {
        if (!closest || Math.abs(x - lifeline.cx) < Math.abs(x - closest.cx)) {
            closest = lifeline;
        }
    }
    return closest;
}

// Lifeline under the cursor (hit test): the closest one, if it is within
// LIFELINE_TOLERANCE horizontally and y is within its vertical extent.
// Otherwise null.
function findLifelineAt(x, y, participantLifelines) {
    const lifeline = findClosestLifeline(x, participantLifelines);
    if (lifeline &&
        Math.abs(x - lifeline.cx) <= LIFELINE_TOLERANCE &&
        y >= lifeline.yTop && y <= lifeline.yBottom) {
        return lifeline;
    }
    return null;
}

// Clamp y to the lifeline's vertical extent, so a cursor above the headers or
// below the lifelines still yields a message position on the lifeline.
function clampYToLifeline(y, lifeline) {
    return Math.min(Math.max(y, lifeline.yTop), lifeline.yBottom);
}

// --- Hover indicator (blue circle on lifeline) ---

function showIndicatorCircle(svgElement, cx, y) {
    if (!indicatorCircle) {
        indicatorCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        indicatorCircle.setAttribute('r', '5');
        indicatorCircle.setAttribute('fill', '#5b9bd5');
        indicatorCircle.setAttribute('opacity', '0.7');
        indicatorCircle.setAttribute('pointer-events', 'none');
    }
    indicatorCircle.setAttribute('cx', cx);
    indicatorCircle.setAttribute('cy', y);
    const g = svgElement.querySelector('g');
    if (g && !indicatorCircle.parentNode) {
        g.appendChild(indicatorCircle);
    }
}

function hideIndicatorCircle() {
    if (indicatorCircle && indicatorCircle.parentNode) {
        indicatorCircle.parentNode.removeChild(indicatorCircle);
    }
}

// --- Ghost arrow (dashed preview of the message being added) ---

function showGhostArrow(svgElement, fromCx, toCx, y) {
    const g = svgElement.querySelector('g');
    if (!g) return;

    if (fromCx === toCx) {
        // A bidirectional self-message is not allowed: show no preview.
        if (isBidirectionalArrow(messageArrowType)) {
            hideGhostArrow();
            return;
        }
        // Self-message: draw a loop going right, down, and back
        hideGhostLine();
        hideGhostArrowTail();
        if (!ghostSelfPath) {
            ghostSelfPath = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
            ghostSelfPath.setAttribute('stroke', '#888');
            ghostSelfPath.setAttribute('stroke-width', '1.5');
            ghostSelfPath.setAttribute('opacity', '0.7');
            ghostSelfPath.setAttribute('fill', 'none');
            ghostSelfPath.setAttribute('pointer-events', 'none');
        }
        ghostSelfPath.setAttribute('stroke-dasharray', isDashedArrow(messageArrowType) ? '4,4' : 'none');
        const loopWidth = 30;
        const loopHeight = 20;
        ghostSelfPath.setAttribute('points',
            `${fromCx},${y} ${fromCx + loopWidth},${y} ${fromCx + loopWidth},${y + loopHeight} ${fromCx},${y + loopHeight}`);
        if (!ghostSelfPath.parentNode) g.appendChild(ghostSelfPath);

        if (!ghostArrow) {
            ghostArrow = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
            ghostArrow.setAttribute('fill', '#888');
            ghostArrow.setAttribute('opacity', '0.7');
            ghostArrow.setAttribute('pointer-events', 'none');
        }
        ghostArrow.setAttribute('points',
            `${fromCx},${y + loopHeight} ${fromCx + 8},${y + loopHeight - 4} ${fromCx + 8},${y + loopHeight + 4}`);
        if (!ghostArrow.parentNode) g.appendChild(ghostArrow);
        return;
    }

    // Normal message: straight dashed line with arrowhead
    hideGhostSelfPath();
    if (!ghostLine) {
        ghostLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        ghostLine.setAttribute('stroke', '#888');
        ghostLine.setAttribute('stroke-width', '1.5');
        ghostLine.setAttribute('opacity', '0.7');
        ghostLine.setAttribute('pointer-events', 'none');
    }
    ghostLine.setAttribute('stroke-dasharray', isDashedArrow(messageArrowType) ? '4,4' : 'none');
    ghostLine.setAttribute('x1', fromCx);
    ghostLine.setAttribute('y1', y);
    ghostLine.setAttribute('x2', toCx);
    ghostLine.setAttribute('y2', y);
    if (!ghostLine.parentNode) g.appendChild(ghostLine);

    if (!ghostArrow) {
        ghostArrow = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
        ghostArrow.setAttribute('fill', '#888');
        ghostArrow.setAttribute('opacity', '0.7');
        ghostArrow.setAttribute('pointer-events', 'none');
    }
    const dir = toCx > fromCx ? 1 : -1;
    const tipX = toCx;
    const baseX = toCx - dir * 8;
    ghostArrow.setAttribute('points',
        `${tipX},${y} ${baseX},${y - 4} ${baseX},${y + 4}`);
    if (!ghostArrow.parentNode) g.appendChild(ghostArrow);

    if (!isBidirectionalArrow(messageArrowType)) {
        hideGhostArrowTail();
        return;
    }

    // Bidirectional: second arrowhead at the origin, pointing toward it
    if (!ghostArrowTail) {
        ghostArrowTail = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
        ghostArrowTail.setAttribute('fill', '#888');
        ghostArrowTail.setAttribute('opacity', '0.7');
        ghostArrowTail.setAttribute('pointer-events', 'none');
    }
    const tailTipX = fromCx;
    const tailBaseX = fromCx + dir * 8;
    ghostArrowTail.setAttribute('points',
        `${tailTipX},${y} ${tailBaseX},${y - 4} ${tailBaseX},${y + 4}`);
    if (!ghostArrowTail.parentNode) g.appendChild(ghostArrowTail);
}

function hideGhostArrowTail() {
    if (ghostArrowTail && ghostArrowTail.parentNode) ghostArrowTail.parentNode.removeChild(ghostArrowTail);
}

function hideGhostLine() {
    if (ghostLine && ghostLine.parentNode) ghostLine.parentNode.removeChild(ghostLine);
}

function hideGhostSelfPath() {
    if (ghostSelfPath && ghostSelfPath.parentNode) ghostSelfPath.parentNode.removeChild(ghostSelfPath);
}

function hideGhostArrow() {
    hideGhostLine();
    hideGhostSelfPath();
    hideGhostArrowTail();
    if (ghostArrow && ghostArrow.parentNode) ghostArrow.parentNode.removeChild(ghostArrow);
}

// --- Message-add mode lifecycle ---

function cancelMessageAddMode() {
    isAddMessageActive = false;
    messageOrigin = null;
    hideGhostArrow();
}

function isSequenceAddMode() {
    return isAddMessageActive ||
        (typeof isActivationAddMode === 'function' && isActivationAddMode()) ||
        (typeof isGroupAddMode === 'function' && isGroupAddMode()) ||
        (typeof isElseAddMode === 'function' && isElseAddMode()) ||
        (typeof isBoxAddMode === 'function' && isBoxAddMode()) ||
        (typeof isNoteAddMode === 'function' && isNoteAddMode());
}

// --- Background context menu (right-click on diagram) ---

// Lifeline-only actions (add message/activation/note/group) require a lifeline
// under the cursor; hide them when the right-click is inside a box but not on a
// lifeline, leaving only the Edit Box / Delete Box items.
function toggleLifelineMenuItems(hasLifeline) {
    ['seq-addMessage', 'seq-addActivation', 'seq-addNote', 'seq-addGroup'].forEach((id) => {
        const li = document.getElementById(id).closest('li');
        if (li) li.style.display = hasLifeline ? '' : 'none';
    });
}

// Show the "Delete activation bar" item if the right-clicked target is an
// activation bar (rect with stroke-width 1; headers use 0.5, the background a
// transparent stroke), and remember the bar for the delete request.
function toggleActivationDeleteItem(target) {
    const onBar = target && target.tagName &&
        target.tagName.toLowerCase() === 'rect' &&
        styleHas(target, {stroke: '#181818', 'stroke-width': 1});
    const item = document.getElementById('seq-deleteActivation-item');
    const divider = document.getElementById('seq-deleteActivation-divider');
    if (onBar) lastclickedsvgelement = target;
    item.style.display = onBar ? '' : 'none';
    divider.style.display = onBar ? '' : 'none';
}

// Show Edit Box / Delete Box when the right-click is inside a box, recording the
// box in contextBoxRect. The divider only shows when lifeline items precede it.
// The box rect has no context-menu handler of its own -- it covers the lifeline
// area, so one would hijack the lifeline right-click -- so the box is detected
// here by hit-testing the recorded box bounds (findEnclosingBox).
function toggleBoxMenuItems(enclosingBox, hasLifeline) {
    const divider = document.getElementById('seq-box-divider');
    const editItem = document.getElementById('seq-editBox-item');
    const deleteItem = document.getElementById('seq-deleteBox-item');
    contextBoxRect = enclosingBox || null;
    divider.style.display = enclosingBox && hasLifeline ? '' : 'none';
    editItem.style.display = enclosingBox ? '' : 'none';
    deleteItem.style.display = enclosingBox ? '' : 'none';
}

function backgroundContextMenu(e, svgElement) {
    e.preventDefault();

    const transformed = svgPointFromEvent(e, svgElement);
    const cx = transformed.x;
    const cy = transformed.y;

    if (isSequenceAddMode()) return;

    const lifeline = findLifelineAt(cx, cy, participantLifelines);
    const enclosingBox =
        typeof findEnclosingBox === 'function' ? findEnclosingBox(cx, cy) : null;

    // Show the menu if the click is on a lifeline or inside a box. Right-
    // clicking empty space that is neither shows nothing.
    if (!lifeline && !enclosingBox) return;

    toggleLifelineMenuItems(!!lifeline);
    if (lifeline) {
        firstClickCoordinates = [lifeline.cx, cy];
        messageOrigin = {cx: lifeline.cx, y: cy, name: lifeline.name};
    }
    toggleActivationDeleteItem(e.target);
    toggleBoxMenuItems(enclosingBox, !!lifeline);

    var contextMenu = document.getElementById('sequence-menu');
    contextMenu.style.display = 'block';
    contextMenu.style.left = e.pageX + 'px';
    contextMenu.style.top = e.pageY + 'px';
}

// --- Mouse interaction handlers ---

// Guards against attaching the container listeners more than once. The
// listeners read the live svg on each event, so they survive re-renders and
// must NOT be re-added per render (doing so stacked stale-closure handlers
// that computed conflicting coordinates).
let lifelineInteractionAttached = false;

// Returns the current diagram svg element (replaced on every render).
function getLiveSequenceSvg() {
    const colb = document.getElementById('colb');
    return colb ? colb.querySelector('svg') : null;
}

function setupLifelineInteraction() {
    if (lifelineInteractionAttached) return;
    lifelineInteractionAttached = true;
    const container = document.getElementById('colb-container');

    // Mousemove: show indicator in normal mode, ghost arrow in message-add mode
    container.addEventListener('mousemove', (e) => {
        const svgContainer = getLiveSequenceSvg();
        if (!svgContainer || !svgContainer.getScreenCTM()) return;
        const transformed = svgPointFromEvent(e, svgContainer);
        const x = transformed.x;
        const y = transformed.y;

        if (isAddMessageActive) {
            const dest = findClosestLifeline(x, participantLifelines);
            if (dest && messageOrigin) {
                showGhostArrow(svgContainer, messageOrigin.cx, dest.cx,
                    clampYToLifeline(y, dest));
            } else {
                hideGhostArrow();
            }
            hideIndicatorCircle();
        } else if (isActivationAddMode()) {
            handleActivationMouseMove(svgContainer, y);
            hideIndicatorCircle();
        } else if (isGroupAddMode()) {
            handleGroupMouseMove(svgContainer, y);
            hideIndicatorCircle();
        } else if (isElseAddMode()) {
            handleElseMouseMove(svgContainer, y);
            hideIndicatorCircle();
        } else if (typeof isBoxAddMode === 'function' && isBoxAddMode()) {
            handleBoxMouseMove(svgContainer, x);
            hideIndicatorCircle();
        } else {
            hideGhostArrow();
            const lifeline = findLifelineAt(x, y, participantLifelines);
            if (lifeline) {
                showIndicatorCircle(svgContainer, lifeline.cx, y);
            } else {
                hideIndicatorCircle();
            }
        }
    });

    // Click: confirm destination and open label dialog
    container.addEventListener('click', (e) => {
        const svgContainer = getLiveSequenceSvg();
        if (!svgContainer || !svgContainer.getScreenCTM()) return;

        // Activation-add mode: confirm the bar end and open the end-type chooser.
        if (isActivationAddMode()) {
            const transformed = svgPointFromEvent(e, svgContainer);
            // Stop propagation so the global menu-dismiss handler does not
            // immediately hide the chooser we are about to show.
            e.stopPropagation();
            handleActivationClick(e, transformed.y);
            return;
        }

        // Group-add mode: click confirms the range from the locked right-click Y.
        if (isGroupAddMode()) {
            const transformed = svgPointFromEvent(e, svgContainer);
            e.stopPropagation();
            handleGroupClick(e, transformed.y);
            return;
        }

        // Else-add mode: click picks the nearest else slot and opens the label modal.
        if (isElseAddMode()) {
            const transformed = svgPointFromEvent(e, svgContainer);
            e.stopPropagation();
            handleElseClick(e, transformed.y);
            return;
        }

        // Box-add mode: click confirms the participant range (by center-x).
        if (typeof isBoxAddMode === 'function' && isBoxAddMode()) {
            const transformed = svgPointFromEvent(e, svgContainer);
            e.stopPropagation();
            handleBoxClick(e, transformed.x);
            return;
        }

        if (!isAddMessageActive || !messageOrigin) return;

        const transformed = svgPointFromEvent(e, svgContainer);

        // Same snapping as the ghost arrow, so the created message always
        // matches the preview: closest lifeline, y clamped to its extent.
        const dest = findClosestLifeline(transformed.x, participantLifelines);
        if (!dest) return;
        // A bidirectional self-message is not allowed: stay in add mode.
        if (isBidirectionalArrow(messageArrowType) && dest.cx === messageOrigin.cx) return;
        const y = clampYToLifeline(transformed.y, dest);

        secondClickCoordinates = [dest.cx, y];
        firstClickCoordinates = [messageOrigin.cx, y];
        const originName = messageOrigin.name;

        cancelMessageAddMode();

        messageEditMode = false;
        $('#participant-modalForm .modal-title').text(
            'Add message from ' + originName + ' to ' + dest.name);
        $('#participant-message-text').val("");
        document.getElementById('participant-message-color-group').style.display = 'block';
        document.getElementById('participant-message-arrow-group').style.display = 'none';
        setColorSelect(document.getElementById('participant-message-color-select'), '');
        $('#participant-modalForm').modal('show');
        $('#participant-modalForm').on('shown.bs.modal', function() {
            $('#participant-message-text').trigger('focus');
        });
    });
}

// --- Event listener registration ---

// Enter message-add mode with the given arrow ('->', '-->', '<->' or '<-->').
function enterMessageAddMode(arrowType) {
    messageArrowType = arrowType;
    isAddMessageActive = true;
    hideIndicatorCircle();
    document.getElementById('sequence-menu').style.display = 'none';
    document.getElementById('seq-message-type-menu').style.display = 'none';
}

function messageEventListeners() {
    // "Add Message" in sequence-menu shows the arrow type submenu
    document.getElementById('seq-addMessage').addEventListener('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        var seqMenu = document.getElementById('sequence-menu');
        var typeMenu = document.getElementById('seq-message-type-menu');
        typeMenu.style.display = 'block';
        typeMenu.style.left = seqMenu.style.left;
        typeMenu.style.top = seqMenu.style.top;
        seqMenu.style.display = 'none';
    });

    // Arrow type submenu items enter message-add mode
    [
        ['addMessageSolid', '->'],
        ['addMessageDashed', '-->'],
        ['addMessageBidirectional', '<->'],
        ['addMessageBidirectionalDashed', '<-->'],
    ].forEach(([id, arrowType]) => {
        document.getElementById(id).addEventListener('click', () => {
            enterMessageAddMode(arrowType);
        });
    });

    // Submit button in the message label modal sends the message to backend
    $('#submit-participant-message').on('click', async () => {
        const element = document.getElementById('colb')
        const svg = element.querySelector('g');

        var newmessage = $('#participant-message-text').val();
        try {
            const plantuml = trimlines(editor.session.getValue());
            let response;
            if (messageEditMode) {
                messageEditMode = false;
                response = await fetch("editMessageText", {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        page: currentPage,
                        'plantuml': plantuml,
                        'svg': svg.innerHTML,
                        'svgelement': lastclickedsvgelement.outerHTML,
                        'text': newmessage,
                        'color': document.getElementById('participant-message-color-select').value,
                        'arrow': document.getElementById('participant-message-arrow-select').value
                    }),
                });
            } else {
                response = await fetch("addMessage", {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        page: currentPage,
                        'plantuml': plantuml,
                        'svg': svg.innerHTML,
                        'message': newmessage,
                        'svgelement': lastclickedsvgelement.outerHTML,
                        'firstcoordinates': firstClickCoordinates,
                        'secondcoordinates': secondClickCoordinates,
                        'arrowtype': messageArrowType,
                        'color': document.getElementById('participant-message-color-select').value,
                    }),
                });
            }
            const data = await response.json();
            setPuml(data.plantuml)
        } catch (error) {
            displayErrorMessage(`Error with fetch API: ${error.message}`, error);
        }
    });

    // Escape closes the arrow type submenu and cancels message-add mode
    document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        document.getElementById('seq-message-type-menu').style.display = 'none';
        if (isAddMessageActive) {
            cancelMessageAddMode();
        }
    });
}
