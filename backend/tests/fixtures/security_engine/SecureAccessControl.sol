// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureAccessControl {
    address public owner;
    bool private initialized;

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier initializer() {
        require(!initialized, "Already initialized");
        initialized = true;
        _;
    }

    // NEGATIVE: Protected with initializer modifier
    function initialize(address _owner) external initializer {
        require(_owner != address(0), "Zero address");
        owner = _owner;
    }

    // NEGATIVE: Protected with onlyOwner modifier
    function setOwner(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Zero address");
        owner = newOwner;
    }

    // NEGATIVE: Authenticated via msg.sender
    function withdrawAll() external onlyOwner {
        (bool s, ) = owner.call{value: address(this).balance}("");
        require(s, "Transfer failed");
    }
}
